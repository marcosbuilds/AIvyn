use std::env;

use anyhow::{Context, Result, bail, ensure};
use serde::Serialize;
use serde_json::{Value, json};
use zeroize::Zeroizing;

use crate::config::{ModelBinding, PrivacyMode, RuntimeConfig};

const NVIDIA_DEFAULT_URL: &str = "https://integrate.api.nvidia.com/v1";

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
        let response = ureq::post(&endpoint)
            .header("Authorization", &format!("Bearer {api_key}"))
            .header("Accept", "application/json")
            .send_json(body)
            .map_err(|_| {
                anyhow::anyhow!(
                    "configured model request failed; credentials and response body were suppressed"
                )
            })?;
        let payload: Value = response
            .into_body()
            .read_json()
            .context("configured model returned invalid JSON")?;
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
}
