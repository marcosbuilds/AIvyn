use std::io::{self, BufRead};
use std::time::Instant;

use anyhow::{Result, bail};
use brain_runtime::MODEL_ID;
use brain_runtime::RUNTIME_VERSION;
use brain_runtime::config::{ChatMemoryMode, PrivacyMode, RuntimeConfig};
use brain_runtime::events::{
    EventSink, JsonLinesEventSink, ProgressPhase, ProgressState, SessionEvent, SessionEventBody,
    SessionInput,
};
use brain_runtime::memory::{MemoryPrivacy, MemoryStore};
use brain_runtime::model::LocalEmbedder;
use brain_runtime::provider::{ChatMessage, ModelClient};
use brain_runtime::session::{
    ClarificationGate, GateError, ModelTurnOutput, parse_model_turn_output,
};

use super::{messages_for_turn, recall_boundary, store_user_episode};

const MAX_SESSION_INPUT_CHARS: usize = 20_000;
const MAX_CLARIFICATION_RESPONSE_CHARS: usize = 4_000;
const MAX_SESSION_CLARIFICATIONS: u64 = 5;

struct SessionEvents<W> {
    sink: JsonLinesEventSink<W>,
    session_id: String,
    sequence: u64,
}

impl<W: io::Write> SessionEvents<W> {
    fn new(writer: W, session_id: String) -> Self {
        Self {
            sink: JsonLinesEventSink::new(writer),
            session_id,
            sequence: 0,
        }
    }

    fn emit(&mut self, turn_id: Option<&str>, body: SessionEventBody) -> Result<()> {
        self.sequence += 1;
        self.sink.emit(&SessionEvent::new(
            self.session_id.clone(),
            turn_id.map(str::to_string),
            self.sequence,
            body,
        ))?;
        Ok(())
    }
}

struct ActiveSessionTurn {
    turn_id: String,
    original_request: String,
    history: Vec<ChatMessage>,
    pending_question: Option<String>,
    clarification_number: u64,
    user_inputs: Vec<(String, Vec<f32>)>,
}

pub(super) fn run(args: &[String]) -> Result<()> {
    if args.len() != 3 {
        bail!("usage: brain session <environment> <owner> <session_id>");
    }
    brain_runtime::config::validate_id("session_id", &args[2])?;
    let config = RuntimeConfig::from_env()?;
    let client = ModelClient::from_env(&config)?;
    let mut embedder = LocalEmbedder::load(&config.embedding_model_dir)?;
    let mut store = MemoryStore::open(&config.database_path)?;
    let stdin = io::stdin();
    let mut events = SessionEvents::new(io::stdout().lock(), args[2].clone());
    let mut sequence = 0_u64;
    let mut active: Option<ActiveSessionTurn> = None;
    let mut clarification_gate = ClarificationGate::default();

    events.emit(
        None,
        SessionEventBody::SessionStarted {
            runtime_version: RUNTIME_VERSION.into(),
            brain_model_id: MODEL_ID.into(),
            model_id: client.model_id().into(),
            memory_mode: config.chat_memory_mode.as_str().into(),
        },
    )?;

    for line in stdin.lock().lines() {
        let line = line?;
        let input = match serde_json::from_str::<SessionInput>(&line) {
            Ok(input) => input,
            Err(_) => {
                events.emit(
                    active.as_ref().map(|turn| turn.turn_id.as_str()),
                    SessionEventBody::InputRejected {
                        code: "invalid_input".into(),
                        message:
                            "A entrada precisa ser um evento JSON válido do contrato da sessão."
                                .into(),
                    },
                )?;
                continue;
            }
        };

        match input {
            SessionInput::EndSession => {
                if let Some(turn) = active.take() {
                    if let Some(question_id) = turn.pending_question {
                        let _ = clarification_gate.cancel(&question_id);
                        events.emit(
                            Some(&turn.turn_id),
                            SessionEventBody::QuestionCancelled { question_id },
                        )?;
                        events.emit(Some(&turn.turn_id), SessionEventBody::TurnCancelled)?;
                    }
                }
                events.emit(None, SessionEventBody::SessionEnded)?;
                return Ok(());
            }
            SessionInput::UserMessage { text } => {
                if active.is_some() {
                    events.emit(
                        active.as_ref().map(|turn| turn.turn_id.as_str()),
                        SessionEventBody::InputRejected {
                            code: if clarification_gate.is_waiting() {
                                "clarification_required".into()
                            } else {
                                "turn_in_progress".into()
                            },
                            message: if clarification_gate.is_waiting() {
                                "Responda à pergunta pendente ou cancele-a antes de iniciar outra tarefa.".into()
                            } else {
                                "A tarefa atual ainda está em andamento.".into()
                            },
                        },
                    )?;
                    continue;
                }
                let text = text.trim();
                if text.is_empty() {
                    events.emit(
                        None,
                        SessionEventBody::InputRejected {
                            code: "empty_message".into(),
                            message: "A mensagem não pode estar vazia.".into(),
                        },
                    )?;
                    continue;
                }
                if text.chars().count() > MAX_SESSION_INPUT_CHARS {
                    events.emit(
                        None,
                        SessionEventBody::InputRejected {
                            code: "message_too_long".into(),
                            message: format!("A mensagem ultrapassa o limite de {MAX_SESSION_INPUT_CHARS} caracteres."),
                        },
                    )?;
                    continue;
                }
                sequence += 1;
                let turn_id = format!("{}-turn-{sequence}", args[2]);
                active = Some(ActiveSessionTurn {
                    turn_id: turn_id.clone(),
                    original_request: text.into(),
                    history: Vec::new(),
                    pending_question: None,
                    clarification_number: 0,
                    user_inputs: Vec::new(),
                });
                events.emit(Some(&turn_id), SessionEventBody::TurnStarted)?;

                let query_started = Instant::now();
                events.emit(
                    Some(&turn_id),
                    SessionEventBody::Progress {
                        phase: ProgressPhase::MemorySearch,
                        state: ProgressState::Started,
                        message: "Buscando memórias autorizadas para esta tarefa.".into(),
                        elapsed_ms: None,
                        item_count: None,
                    },
                )?;
                let query_embedding = match embedder.encode(text) {
                    Ok(embedding) => embedding,
                    Err(_) => {
                        fail_session_turn(
                            &mut events,
                            &mut active,
                            &turn_id,
                            "memory_embedding_failed",
                            "Não consegui preparar a tarefa para a busca de memória.",
                        )?;
                        continue;
                    }
                };
                if let Some(turn) = active.as_mut() {
                    turn.user_inputs
                        .push((text.to_string(), query_embedding.clone()));
                }
                let hits = match store.recall_hybrid(
                    &args[0],
                    &args[1],
                    &query_embedding,
                    text,
                    6,
                    recall_boundary(&config),
                ) {
                    Ok(hits) => hits,
                    Err(_) => {
                        fail_session_turn(
                            &mut events,
                            &mut active,
                            &turn_id,
                            "memory_search_failed",
                            "Não consegui concluir a busca de memória para esta tarefa.",
                        )?;
                        continue;
                    }
                };
                events.emit(
                    Some(&turn_id),
                    SessionEventBody::Progress {
                        phase: ProgressPhase::MemorySearch,
                        state: ProgressState::Completed,
                        message: "Busca de memória concluída.".into(),
                        elapsed_ms: Some(
                            query_started.elapsed().as_millis().min(u64::MAX as u128) as u64
                        ),
                        item_count: Some(hits.len()),
                    },
                )?;
                let messages = messages_for_session_turn(
                    client.provider(),
                    client.model_id(),
                    client.developer(),
                    &hits,
                    &[],
                    text,
                );
                let output = match complete_session_turn(&client, &messages, &mut events, &turn_id)
                {
                    Ok(output) => output,
                    Err(_) => {
                        active = None;
                        events.emit(
                            Some(&turn_id),
                            SessionEventBody::TurnFailed {
                                code: "model_unavailable".into(),
                                message: "O modelo não concluiu esta etapa. A sessão continua disponível para uma nova mensagem.".into(),
                            },
                        )?;
                        continue;
                    }
                };
                finish_or_pause_turn(
                    output,
                    &mut active,
                    &mut clarification_gate,
                    &mut events,
                    &args[0],
                    &args[1],
                    &mut store,
                    &config,
                )?;
            }
            SessionInput::ClarificationResponse { question_id, text } => {
                let Some(turn) = active.as_mut() else {
                    emit_gate_rejection(&mut events, None, GateError::NoQuestionPending)?;
                    continue;
                };
                let turn_id = turn.turn_id.clone();
                if !clarification_gate.is_waiting() {
                    emit_gate_rejection(&mut events, Some(&turn_id), GateError::NoQuestionPending)?;
                    continue;
                }
                if let Err(error) = clarification_gate.answer(&question_id) {
                    emit_gate_rejection(&mut events, Some(&turn_id), error)?;
                    continue;
                }
                let text = text.trim();
                if text.is_empty() {
                    clarification_gate.request(question_id.clone())?;
                    events.emit(
                        Some(&turn_id),
                        SessionEventBody::InputRejected {
                            code: "empty_clarification".into(),
                            message:
                                "A resposta não pode estar vazia; a pergunta continua pendente."
                                    .into(),
                        },
                    )?;
                    continue;
                }
                if text.chars().count() > MAX_CLARIFICATION_RESPONSE_CHARS {
                    clarification_gate.request(question_id.clone())?;
                    events.emit(
                        Some(&turn_id),
                        SessionEventBody::InputRejected {
                            code: "clarification_too_long".into(),
                            message: format!("A resposta ultrapassa o limite de {MAX_CLARIFICATION_RESPONSE_CHARS} caracteres; a pergunta continua pendente."),
                        },
                    )?;
                    continue;
                }
                let answered_question = turn.pending_question.take().unwrap_or_default();
                let answer_embedding = match embedder.encode(text) {
                    Ok(embedding) => embedding,
                    Err(_) => {
                        clarification_gate.request(question_id.clone())?;
                        turn.pending_question = Some(answered_question);
                        events.emit(
                            Some(&turn_id),
                            SessionEventBody::InputRejected {
                                code: "clarification_embedding_failed".into(),
                                message: "Não consegui preparar essa resposta para a memória; a pergunta continua pendente.".into(),
                            },
                        )?;
                        continue;
                    }
                };
                turn.user_inputs.push((text.to_string(), answer_embedding));
                events.emit(
                    Some(&turn_id),
                    SessionEventBody::ClarificationAnswered { question_id },
                )?;
                turn.history.push(ChatMessage {
                    role: "assistant".into(),
                    content: answered_question.clone(),
                });
                turn.history.push(ChatMessage {
                    role: "user".into(),
                    content: text.into(),
                });
                let retrieval_query = format!(
                    "Original task: {}. Clarification asked: {}. User answer: {}",
                    turn.original_request, answered_question, text
                );
                let query_started = Instant::now();
                events.emit(
                    Some(&turn_id),
                    SessionEventBody::Progress {
                        phase: ProgressPhase::MemorySearch,
                        state: ProgressState::Started,
                        message: "Atualizando as memórias relevantes com a resposta recebida."
                            .into(),
                        elapsed_ms: None,
                        item_count: None,
                    },
                )?;
                let query_embedding = match embedder.encode(&retrieval_query) {
                    Ok(embedding) => embedding,
                    Err(_) => {
                        fail_session_turn(
                            &mut events,
                            &mut active,
                            &turn_id,
                            "memory_embedding_failed",
                            "Não consegui atualizar a busca de memória com a resposta recebida.",
                        )?;
                        continue;
                    }
                };
                let hits = match store.recall_hybrid(
                    &args[0],
                    &args[1],
                    &query_embedding,
                    &retrieval_query,
                    6,
                    recall_boundary(&config),
                ) {
                    Ok(hits) => hits,
                    Err(_) => {
                        fail_session_turn(
                            &mut events,
                            &mut active,
                            &turn_id,
                            "memory_search_failed",
                            "Não consegui atualizar a busca de memória com a resposta recebida.",
                        )?;
                        continue;
                    }
                };
                events.emit(
                    Some(&turn_id),
                    SessionEventBody::Progress {
                        phase: ProgressPhase::MemorySearch,
                        state: ProgressState::Completed,
                        message: "Busca de memória atualizada.".into(),
                        elapsed_ms: Some(
                            query_started.elapsed().as_millis().min(u64::MAX as u128) as u64
                        ),
                        item_count: Some(hits.len()),
                    },
                )?;
                let continuation = format!(
                    "Continue the same task using the user's clarification. Original request: {}",
                    turn.original_request
                );
                let messages = messages_for_session_turn(
                    client.provider(),
                    client.model_id(),
                    client.developer(),
                    &hits,
                    &turn.history,
                    &continuation,
                );
                let output = match complete_session_turn(&client, &messages, &mut events, &turn_id)
                {
                    Ok(output) => output,
                    Err(_) => {
                        active = None;
                        events.emit(
                            Some(&turn_id),
                            SessionEventBody::TurnFailed {
                                code: "model_unavailable".into(),
                                message: "O modelo não concluiu esta etapa. A sessão continua disponível para uma nova mensagem.".into(),
                            },
                        )?;
                        continue;
                    }
                };
                finish_or_pause_turn(
                    output,
                    &mut active,
                    &mut clarification_gate,
                    &mut events,
                    &args[0],
                    &args[1],
                    &mut store,
                    &config,
                )?;
            }
            SessionInput::CancelQuestion { question_id } => {
                let Some(turn) = active.as_mut() else {
                    emit_gate_rejection(&mut events, None, GateError::NoQuestionPending)?;
                    continue;
                };
                if let Err(error) = clarification_gate.cancel(&question_id) {
                    emit_gate_rejection(&mut events, Some(&turn.turn_id), error)?;
                    continue;
                }
                let turn_id = turn.turn_id.clone();
                turn.pending_question = None;
                active = None;
                events.emit(
                    Some(&turn_id),
                    SessionEventBody::QuestionCancelled { question_id },
                )?;
                events.emit(Some(&turn_id), SessionEventBody::TurnCancelled)?;
            }
        }
    }

    if let Some(turn) = active.take() {
        if let Some(question_id) = turn.pending_question {
            let _ = clarification_gate.cancel(&question_id);
            events.emit(
                Some(&turn.turn_id),
                SessionEventBody::QuestionCancelled { question_id },
            )?;
            events.emit(Some(&turn.turn_id), SessionEventBody::TurnCancelled)?;
        }
    }
    events.emit(None, SessionEventBody::SessionEnded)?;
    Ok(())
}

fn emit_gate_rejection<W: io::Write>(
    events: &mut SessionEvents<W>,
    turn_id: Option<&str>,
    error: GateError,
) -> Result<()> {
    let (code, message) = match error {
        GateError::AlreadyWaiting => (
            "question_already_pending",
            "Já existe uma pergunta aguardando resposta.",
        ),
        GateError::NoQuestionPending => (
            "no_question_pending",
            "Não há pergunta pendente nesta sessão.",
        ),
        GateError::QuestionIdMismatch => (
            "question_id_mismatch",
            "A resposta precisa apontar para o ID da pergunta atualmente pendente.",
        ),
    };
    events.emit(
        turn_id,
        SessionEventBody::InputRejected {
            code: code.into(),
            message: message.into(),
        },
    )
}

fn fail_session_turn<W: io::Write>(
    events: &mut SessionEvents<W>,
    active: &mut Option<ActiveSessionTurn>,
    turn_id: &str,
    code: &str,
    message: &str,
) -> Result<()> {
    *active = None;
    events.emit(
        Some(turn_id),
        SessionEventBody::TurnFailed {
            code: code.into(),
            message: message.into(),
        },
    )
}

fn complete_session_turn<W: io::Write>(
    client: &ModelClient,
    messages: &[ChatMessage],
    events: &mut SessionEvents<W>,
    turn_id: &str,
) -> Result<ModelTurnOutput> {
    let reply = complete_model_request(|| client.complete(messages, 768), events, turn_id)?;
    Ok(parse_model_turn_output(&reply.content))
}

fn complete_model_request<W: io::Write>(
    complete: impl FnOnce() -> Result<brain_runtime::provider::ModelReply>,
    events: &mut SessionEvents<W>,
    turn_id: &str,
) -> Result<brain_runtime::provider::ModelReply> {
    let started = Instant::now();
    events.emit(
        Some(turn_id),
        SessionEventBody::Progress {
            phase: ProgressPhase::ModelResponse,
            state: ProgressState::Started,
            message: "O modelo está trabalhando nesta etapa.".into(),
            elapsed_ms: None,
            item_count: None,
        },
    )?;
    let reply = complete()?;
    events.emit(
        Some(turn_id),
        SessionEventBody::Progress {
            phase: ProgressPhase::ModelResponse,
            state: ProgressState::Completed,
            message: "O modelo concluiu esta etapa.".into(),
            elapsed_ms: Some(started.elapsed().as_millis().min(u64::MAX as u128) as u64),
            item_count: None,
        },
    )?;
    Ok(reply)
}

fn finish_or_pause_turn<W: io::Write>(
    output: ModelTurnOutput,
    active: &mut Option<ActiveSessionTurn>,
    clarification_gate: &mut ClarificationGate,
    events: &mut SessionEvents<W>,
    environment_id: &str,
    owner_id: &str,
    store: &mut MemoryStore,
    config: &RuntimeConfig,
) -> Result<()> {
    let Some(turn) = active.as_mut() else {
        bail!("model result arrived without an active turn")
    };
    match output {
        ModelTurnOutput::Clarification { question, choices } => {
            if turn.clarification_number >= MAX_SESSION_CLARIFICATIONS {
                let turn_id = turn.turn_id.clone();
                *active = None;
                events.emit(
                    Some(&turn_id),
                    SessionEventBody::TurnFailed {
                        code: "clarification_limit".into(),
                        message: format!(
                            "A tarefa atingiu o limite de {MAX_SESSION_CLARIFICATIONS} perguntas de esclarecimento."
                        ),
                    },
                )?;
                return Ok(());
            }
            turn.clarification_number += 1;
            let question_id = format!("{}-question-{}", turn.turn_id, turn.clarification_number);
            clarification_gate.request(question_id.clone())?;
            turn.pending_question = Some(question.clone());
            events.emit(
                Some(&turn.turn_id),
                SessionEventBody::ClarificationRequested {
                    question_id,
                    question,
                    choices,
                },
            )?;
        }
        ModelTurnOutput::Answer { text } => {
            events.emit(
                Some(&turn.turn_id),
                SessionEventBody::AssistantMessage { text },
            )?;
            if config.chat_memory_mode == ChatMemoryMode::UserEpisodes {
                let privacy = match config.privacy_mode {
                    PrivacyMode::LocalOnly => MemoryPrivacy::LocalOnly,
                    PrivacyMode::RemoteAllowed => MemoryPrivacy::RemoteAllowed,
                };
                events.emit(
                    Some(&turn.turn_id),
                    SessionEventBody::Progress {
                        phase: ProgressPhase::MemorySave,
                        state: ProgressState::Started,
                        message: "Salvando as falas desta tarefa na memória pessoal.".into(),
                        elapsed_ms: None,
                        item_count: None,
                    },
                )?;
                let save_started = Instant::now();
                let mut saved = 0;
                let mut save_failed = false;
                for (user_input, embedding) in &turn.user_inputs {
                    if store_user_episode(
                        store,
                        environment_id,
                        owner_id,
                        user_input,
                        embedding,
                        privacy,
                    )
                    .is_err()
                    {
                        save_failed = true;
                        break;
                    }
                    saved += 1;
                }
                events.emit(
                    Some(&turn.turn_id),
                    SessionEventBody::Progress {
                        phase: ProgressPhase::MemorySave,
                        state: if save_failed {
                            ProgressState::Failed
                        } else {
                            ProgressState::Completed
                        },
                        message: if save_failed {
                            format!("A resposta foi concluída, mas só {saved} de {} falas foram salvas na memória pessoal.", turn.user_inputs.len())
                        } else {
                            "As falas foram salvas na memória pessoal.".into()
                        },
                        elapsed_ms: Some(
                            save_started.elapsed().as_millis().min(u64::MAX as u128) as u64
                        ),
                        item_count: Some(saved),
                    },
                )?;
            }
            events.emit(Some(&turn.turn_id), SessionEventBody::TurnCompleted)?;
            *active = None;
        }
    }
    Ok(())
}

fn messages_for_session_turn(
    provider: &str,
    model_id: &str,
    developer: Option<&str>,
    hits: &[brain_runtime::memory::RecallHit],
    history: &[ChatMessage],
    question: &str,
) -> Vec<ChatMessage> {
    let mut messages = messages_for_turn(provider, model_id, developer, hits, history, question);
    messages[0].content.push_str(
        " Return exactly one JSON object and no Markdown. Use {\"type\":\"answer\",\"text\":\"...\"} when you can proceed. Use {\"type\":\"clarification\",\"question\":\"one concise essential question\",\"choices\":[\"...\"]} only when missing information materially changes a safe or correct continuation. Choices are optional and limited to five. Never include analysis, hidden reasoning, or progress claims in the JSON. Do not ask for details already present in the conversation or retrieved memory. After the user answers, continue the same task and do not restart it.",
    );
    messages
}

#[cfg(test)]
mod tests {
    use super::*;
    use brain_runtime::events::ProgressState;
    use brain_runtime::provider::ModelReply;

    #[test]
    fn model_wait_emits_only_observed_phase_boundaries() -> Result<()> {
        let mut events = SessionEvents::new(Vec::new(), "session-test".into());
        let reply = complete_model_request(
            || {
                std::thread::sleep(std::time::Duration::from_millis(10_100));
                Ok(ModelReply {
                    model_id: "mock-backend".into(),
                    content: "ok".into(),
                    prompt_tokens: None,
                    completion_tokens: None,
                })
            },
            &mut events,
            "session-test-turn-1",
        )?;

        assert_eq!(reply.content, "ok");
        let output =
            String::from_utf8(events.sink.into_inner()).expect("event stream is valid UTF-8");
        let records = output
            .lines()
            .map(serde_json::from_str::<SessionEvent>)
            .collect::<std::result::Result<Vec<_>, _>>()?;
        assert_eq!(records.len(), 2);
        assert!(matches!(
            records[0].body,
            SessionEventBody::Progress {
                state: ProgressState::Started,
                ..
            }
        ));
        assert!(matches!(
            records[1].body,
            SessionEventBody::Progress {
                state: ProgressState::Completed,
                elapsed_ms: Some(_),
                ..
            }
        ));
        assert_eq!(records[0].sequence, 1);
        assert_eq!(records[1].sequence, 2);
        Ok(())
    }
}
