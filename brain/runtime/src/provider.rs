use std::env;

use anyhow::{Context, Result, bail, ensure};
use serde::Serialize;
use serde_json::{Value, json};
use zeroize::Zeroizing;

use crate::config::{ModelBinding, PrivacyMode, RuntimeConfig};

const NVIDIA_DEFAULT_URL: &str = "https://integrate.api.nvidia.com/v1";
const MAX_SERVICE_UNAVAILABLE_RETRIES: usize = 2;

#[derive(Clone, Debug, Serialize)]
pub struct ModelReply {
    pub model_id: String,
    pub content: String,
    pub prompt_tokens: Option<u64>,
    pub completion_tokens: Option<u64>,
}

#[derive(Clone, Debug, Serialize)]
pub struct ChatMessage {
    pub role: String,
    pub content: String,
}

pub struct ModelClient {
    binding: ModelBinding,
    api_key: Option<Zeroizing<String>>,
}

impl ModelClient {
    pub fn from_env(config: &RuntimeConfig) -> Result<Self> {
        ensure!(
            config.privacy_mode == PrivacyMode::RemoteAllowed
                || config
                    .model
                    .as_ref()
                    .is_some_and(|model| model.provider == "local"),
            "a remote model is blocked by BRAIN_PRIVACY_MODE=local_only"
        );
        let binding = config
            .model
            .clone()
            .context("no language model is configured")?;
        Self::new(binding)
    }

    pub fn new(binding: ModelBinding) -> Result<Self> {
        let api_key = env::var("BRAIN_MODEL_API_KEY")
            .ok()
            .filter(|key| !key.is_empty())
            .map(Zeroizing::new);
        if binding.provider != "local" && api_key.is_none() {
            bail!("BRAIN_MODEL_API_KEY is required for this provider");
        }
        let base_url = binding.base_url.as_deref().unwrap_or_else(|| {
            if binding.provider == "nvidia" {
                NVIDIA_DEFAULT_URL
            } else {
                ""
            }
        });
        validate_endpoint(&binding.provider, base_url)?;
        Ok(Self { binding, api_key })
    }

    pub fn model_id(&self) -> &str {
        &self.binding.model_id
    }

    pub fn provider(&self) -> &str {
        &self.binding.provider
    }

    pub fn developer(&self) -> Option<&str> {
        self.binding.developer.as_deref()
    }

    pub fn complete(&self, messages: &[ChatMessage], max_tokens: u32) -> Result<ModelReply> {
        ensure!(
            max_tokens > 0 && max_tokens <= 4096,
            "max_tokens must be between 1 and 4096"
        );
        ensure!(
            !messages.is_empty(),
            "model request needs at least one message"
        );
        if self.binding.provider == "local" {
            bail!("local language model transport is not connected yet");
        }
        let base_url = self
            .binding
            .base_url
            .as_deref()
            .unwrap_or(NVIDIA_DEFAULT_URL)
            .trim_end_matches('/');
        let endpoint = format!("{base_url}/chat/completions");
        let body = json!({
            "model": self.binding.model_id,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": 0.2,
            "stream": false
        });
        let api_key = self.api_key.as_ref().map(|key| key.as_str()).unwrap_or("");
        let payload = send_chat_request(&endpoint, api_key, &body)?;
        let choice = payload["choices"]
            .get(0)
            .context("configured model returned no choices")?;
        let content = choice["message"]["content"]
            .as_str()
            .context("configured model returned no text content")?
            .to_string();
        let model_id = payload["model"]
            .as_str()
            .unwrap_or(&self.binding.model_id)
            .to_string();
        Ok(ModelReply {
            model_id,
            content,
            prompt_tokens: payload["usage"]["prompt_tokens"].as_u64(),
            completion_tokens: payload["usage"]["completion_tokens"].as_u64(),
        })
    }
}

fn send_chat_request(endpoint: &str, api_key: &str, body: &Value) -> Result<Value> {
    let mut retries = 0;
    loop {
        let result = ureq::post(endpoint)
            .header("Authorization", &format!("Bearer {api_key}"))
            .header("Accept", "application/json")
            .send_json(body.clone());
        match result {
            Ok(response) => {
                return response
                    .into_body()
                    .read_json()
                    .context("configured model returned invalid JSON");
            }
            Err(error @ ureq::Error::StatusCode(503))
                if retries < MAX_SERVICE_UNAVAILABLE_RETRIES =>
            {
                let delay_ms = 500u64 * (1u64 << retries);
                retries += 1;
                std::thread::sleep(std::time::Duration::from_millis(delay_ms));
                drop(error);
            }
            Err(error) => return Err(provider_request_error(error)),
        }
    }
}

fn provider_request_error(error: ureq::Error) -> anyhow::Error {
    match error {
        ureq::Error::StatusCode(status) => anyhow::anyhow!(
            "configured model request failed with HTTP status {status}; response body and credentials were suppressed"
        ),
        _ => anyhow::anyhow!(
            "configured model transport failed; response details and credentials were suppressed"
        ),
    }
}

fn validate_endpoint(provider: &str, endpoint: &str) -> Result<()> {
    ensure!(
        !endpoint.is_empty(),
        "BRAIN_MODEL_BASE_URL is required for the selected provider"
    );
    if provider == "nvidia" {
        ensure!(
            endpoint.trim_end_matches('/') == NVIDIA_DEFAULT_URL,
            "NVIDIA provider must use the official integrate.api.nvidia.com endpoint"
        );
        return Ok(());
    }
    let is_https = endpoint.starts_with("https://");
    let is_local =
        endpoint.starts_with("http://127.0.0.1") || endpoint.starts_with("http://localhost");
    ensure!(
        is_https || is_local,
        "model endpoint must use HTTPS, except for a loopback local model"
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn remote_provider_endpoint_rejects_plain_http() {
        let result = validate_endpoint("openai_compatible", "http://model.example/v1");
        assert!(result.is_err());
    }

    #[test]
    fn local_loopback_endpoint_is_accepted() -> Result<()> {
        validate_endpoint("openai_compatible", "http://127.0.0.1:11434/v1")
    }

    #[test]
    fn provider_http_error_reports_status_without_response_body() {
        let message = provider_request_error(ureq::Error::StatusCode(429)).to_string();
        assert!(message.contains("HTTP status 429"));
        assert!(message.contains("response body and credentials were suppressed"));
    }

    #[test]
    fn retries_temporary_service_unavailable_once_before_success() -> Result<()> {
        use std::io::{Read, Write};
        use std::net::TcpListener;

        let listener = TcpListener::bind("127.0.0.1:0")?;
        let endpoint = format!("http://{}/chat/completions", listener.local_addr()?);
        let server = std::thread::spawn(move || -> std::io::Result<usize> {
            for attempt in 0..2 {
                let (mut stream, _) = listener.accept()?;
                stream.set_read_timeout(Some(std::time::Duration::from_secs(2)))?;
                let mut request = Vec::new();
                loop {
                    let mut chunk = [0; 1024];
                    let read = stream.read(&mut chunk)?;
                    if read == 0 {
                        break;
                    }
                    request.extend_from_slice(&chunk[..read]);
                    if let Some(headers_end) = request
                        .windows(4)
                        .position(|window| window == b"\r\n\r\n")
                        .map(|position| position + 4)
                    {
                        let headers = String::from_utf8_lossy(&request[..headers_end]);
                        let body_len = headers
                            .lines()
                            .find_map(|line| {
                                line.strip_prefix("Content-Length:")
                                    .or_else(|| line.strip_prefix("content-length:"))
                            })
                            .and_then(|value| value.trim().parse::<usize>().ok())
                            .unwrap_or(0);
                        if request.len() >= headers_end + body_len {
                            break;
                        }
                    }
                }
                let body = if attempt == 0 {
                    String::new()
                } else {
                    r#"{"model":"synthetic","choices":[{"message":{"content":"ok"}}],"usage":{"prompt_tokens":1,"completion_tokens":1}}"#.into()
                };
                let status = if attempt == 0 {
                    "503 Service Unavailable"
                } else {
                    "200 OK"
                };
                let response = format!(
                    "HTTP/1.1 {status}\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}",
                    body.len()
                );
                stream.write_all(response.as_bytes())?;
                stream.flush()?;
            }
            Ok(2)
        });

        let payload = send_chat_request(&endpoint, "test-only", &json!({"messages": []}))?;
        assert_eq!(payload["choices"][0]["message"]["content"], "ok");
        assert_eq!(server.join().expect("mock server thread")?, 2);
        Ok(())
    }
}
