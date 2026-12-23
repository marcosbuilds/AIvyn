use serde::Deserialize;

const MAX_CLARIFICATION_CHOICES: usize = 5;
const MAX_CLARIFICATION_QUESTION_CHARS: usize = 2_000;
const MAX_CLARIFICATION_CHOICE_CHARS: usize = 300;

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum ModelTurnOutput {
    Answer {
        text: String,
    },
    Clarification {
        question: String,
        choices: Vec<String>,
    },
}

#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct ClarificationGate {
    pending_question_id: Option<String>,
}

impl ClarificationGate {
    pub fn is_waiting(&self) -> bool {
        self.pending_question_id.is_some()
    }

    pub fn request(&mut self, question_id: impl Into<String>) -> Result<(), GateError> {
        if self.is_waiting() {
            return Err(GateError::AlreadyWaiting);
        }
        self.pending_question_id = Some(question_id.into());
        Ok(())
    }

    pub fn answer(&mut self, question_id: &str) -> Result<(), GateError> {
        self.resolve(question_id)
    }

    pub fn cancel(&mut self, question_id: &str) -> Result<(), GateError> {
        self.resolve(question_id)
    }

    fn resolve(&mut self, question_id: &str) -> Result<(), GateError> {
        match self.pending_question_id.as_deref() {
            Some(pending) if pending == question_id => {
                self.pending_question_id = None;
                Ok(())
            }
            Some(_) => Err(GateError::QuestionIdMismatch),
            None => Err(GateError::NoQuestionPending),
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum GateError {
    AlreadyWaiting,
    NoQuestionPending,
    QuestionIdMismatch,
}

impl std::fmt::Display for GateError {
    fn fmt(&self, formatter: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        formatter.write_str(match self {
            Self::AlreadyWaiting => "a clarification is already pending",
            Self::NoQuestionPending => "no clarification is pending",
            Self::QuestionIdMismatch => {
                "clarification response does not match the pending question"
            }
        })
    }
}

impl std::error::Error for GateError {}

#[derive(Deserialize)]
#[serde(tag = "type", rename_all = "snake_case")]
enum ModelTurnEnvelope {
    Answer {
        text: String,
    },
    Clarification {
        question: String,
        #[serde(default)]
        choices: Vec<String>,
    },
}

pub fn parse_model_turn_output(raw: &str) -> ModelTurnOutput {
    let candidate = strip_markdown_fence(raw.trim());
    let parsed = serde_json::from_str::<ModelTurnEnvelope>(candidate);
    match parsed {
        Ok(ModelTurnEnvelope::Answer { text }) if !text.trim().is_empty() => {
            ModelTurnOutput::Answer { text }
        }
        Ok(ModelTurnEnvelope::Clarification { question, choices })
            if valid_question(&question) && valid_choices(&choices) =>
        {
            ModelTurnOutput::Clarification { question, choices }
        }
        _ => ModelTurnOutput::Answer {
            text: raw.trim().to_string(),
        },
    }
}

fn valid_question(question: &str) -> bool {
    !question.trim().is_empty() && question.chars().count() <= MAX_CLARIFICATION_QUESTION_CHARS
}

fn valid_choices(choices: &[String]) -> bool {
    choices.len() <= MAX_CLARIFICATION_CHOICES
        && choices.iter().all(|choice| {
            !choice.trim().is_empty() && choice.chars().count() <= MAX_CLARIFICATION_CHOICE_CHARS
        })
}

fn strip_markdown_fence(raw: &str) -> &str {
    const OPENING: &str = "\u{60}\u{60}\u{60}json";
    const CLOSING: &str = "\u{60}\u{60}\u{60}";
    let Some(after_opening) = raw.strip_prefix(OPENING) else {
        return raw;
    };
    after_opening
        .strip_suffix(CLOSING)
        .map(str::trim)
        .unwrap_or(raw)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_answer_envelope_and_ignores_extra_internal_fields() {
        assert_eq!(
            parse_model_turn_output(
                r#"{"type":"answer","text":"A memória fica separada.","analysis":"private"}"#
            ),
            ModelTurnOutput::Answer {
                text: "A memória fica separada.".into()
            }
        );
    }

    #[test]
    fn parses_a_bounded_clarification_request() {
        assert_eq!(
            parse_model_turn_output(
                r#"{"type":"clarification","question":"Qual ambiente você quer usar?","choices":["laboratório","produção"]}"#
            ),
            ModelTurnOutput::Clarification {
                question: "Qual ambiente você quer usar?".into(),
                choices: vec!["laboratório".into(), "produção".into()],
            }
        );
        let fenced = format!(
            "{}\n{{\"type\":\"answer\",\"text\":\"ok\"}}\n{}",
            "\u{60}\u{60}\u{60}json", "\u{60}\u{60}\u{60}"
        );
        assert_eq!(
            parse_model_turn_output(&fenced),
            ModelTurnOutput::Answer { text: "ok".into() }
        );
    }

    #[test]
    fn invalid_or_unstructured_model_output_falls_back_to_plain_answer() {
        assert_eq!(
            parse_model_turn_output("A resposta é 42."),
            ModelTurnOutput::Answer {
                text: "A resposta é 42.".into()
            }
        );
        assert_eq!(
            parse_model_turn_output(r#"{"type":"clarification","question":" "}"#),
            ModelTurnOutput::Answer {
                text: r#"{"type":"clarification","question":" "}"#.into()
            }
        );
    }

    #[test]
    fn clarification_gate_keeps_waiting_on_wrong_id_and_resolves_exactly_once() {
        let mut gate = ClarificationGate::default();
        gate.request("turn-1-question-1").unwrap();
        assert!(gate.is_waiting());
        assert_eq!(
            gate.answer("turn-1-question-old"),
            Err(GateError::QuestionIdMismatch)
        );
        assert!(gate.is_waiting());
        gate.answer("turn-1-question-1").unwrap();
        assert!(!gate.is_waiting());
        assert_eq!(
            gate.answer("turn-1-question-1"),
            Err(GateError::NoQuestionPending)
        );
    }
}
