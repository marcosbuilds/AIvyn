use std::env;
use std::path::PathBuf;

use anyhow::{Context, Result, bail, ensure};
use serde::Serialize;

#[derive(Clone, Debug, Serialize)]
pub struct RuntimeConfig {
    pub environment_id: String,
    pub database_path: PathBuf,
    pub embedding_model_dir: PathBuf,
    pub privacy_mode: PrivacyMode,
    pub model: Option<ModelBinding>,
}

#[derive(Clone, Copy, Debug, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum PrivacyMode {
    LocalOnly,
    RemoteAllowed,
}

#[derive(Clone, Debug, Serialize)]
pub struct ModelBinding {
    pub provider: String,
    pub model_id: String,
    pub developer: Option<String>,
    pub base_url: Option<String>,
    pub api_key_configured: bool,
}

impl RuntimeConfig {
    pub fn from_env() -> Result<Self> {
        let workspace = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../..");
        let environment_id = env::var("BRAIN_ENVIRONMENT").unwrap_or_else(|_| "local".into());
        validate_id("BRAIN_ENVIRONMENT", &environment_id)?;
        let database_path = env::var_os("BRAIN_MEMORY_DB")
            .map(PathBuf::from)
            .unwrap_or_else(|| workspace.join("local/runtime/brain-memory.sqlite3"));
        let embedding_model_dir = env::var_os("BRAIN_EMBEDDING_MODEL_DIR")
            .map(PathBuf::from)
            .unwrap_or_else(|| workspace.join("local/runtime/fastembed-cache/models--Qdrant--paraphrase-multilingual-MiniLM-L12-v2-onnx-Q/snapshots/faf4aa4225822f3bc6376869cb1164e8e3feedd0"));
        let privacy_mode = match env::var("BRAIN_PRIVACY_MODE")
            .unwrap_or_else(|_| "local_only".into())
            .as_str()
        {
            "local_only" => PrivacyMode::LocalOnly,
            "remote_allowed" => PrivacyMode::RemoteAllowed,
            value => bail!("BRAIN_PRIVACY_MODE must be local_only or remote_allowed, got {value}"),
        };
        let provider = env::var("BRAIN_MODEL_PROVIDER")
            .ok()
            .filter(|value| !value.trim().is_empty());
        let model_id = env::var("BRAIN_MODEL_ID")
            .ok()
            .filter(|value| !value.trim().is_empty());
        let developer = env::var("BRAIN_MODEL_DEVELOPER")
            .ok()
            .map(|value| value.trim().to_string())
            .filter(|value| !value.is_empty());
        if let Some(value) = &developer {
            ensure!(
                value.len() <= 128,
                "BRAIN_MODEL_DEVELOPER exceeds 128 bytes"
            );
            ensure!(
                !value.chars().any(char::is_control),
                "BRAIN_MODEL_DEVELOPER cannot contain control characters"
            );
        }
        let base_url = env::var("BRAIN_MODEL_BASE_URL")
            .ok()
            .filter(|value| !value.trim().is_empty());
        let api_key_configured =
            env::var_os("BRAIN_MODEL_API_KEY").is_some_and(|value| !value.is_empty());
        let model = match (provider, model_id) {
            (None, None) if base_url.is_none() && !api_key_configured && developer.is_none() => {
                None
            }
            (Some(provider), Some(model_id)) => {
                if !matches!(provider.as_str(), "nvidia" | "openai_compatible" | "local") {
                    bail!("BRAIN_MODEL_PROVIDER must be nvidia, openai_compatible, or local");
                }
                if privacy_mode == PrivacyMode::LocalOnly && provider != "local" {
                    bail!("remote model provider is blocked by BRAIN_PRIVACY_MODE=local_only");
                }
                if provider != "local" && !api_key_configured {
                    bail!("BRAIN_MODEL_API_KEY is required for the configured remote model");
                }
                let base_url = base_url.or_else(|| {
                    if provider == "nvidia" {
                        Some("https://integrate.api.nvidia.com/v1".to_string())
                    } else {
                        None
                    }
                });
                Some(ModelBinding {
                    provider,
                    model_id,
                    developer,
                    base_url,
                    api_key_configured,
                })
            }
            _ => bail!(
                "configure BRAIN_MODEL_PROVIDER and BRAIN_MODEL_ID together; only one model binding is accepted"
            ),
        };
        Ok(Self {
            environment_id,
            database_path,
            embedding_model_dir,
            privacy_mode,
            model,
        })
    }
}

pub fn validate_id(name: &str, value: &str) -> Result<()> {
    if value.is_empty()
        || value.len() > 128
        || !value
            .bytes()
            .all(|byte| byte.is_ascii_alphanumeric() || b"._:/-".contains(&byte))
    {
        bail!("{name} must be 1..128 ASCII letters, digits, or . _ : / -");
    }
    Ok(())
}

pub fn ensure_parent(path: &std::path::Path) -> Result<()> {
    if let Some(parent) = path.parent() {
        std::fs::create_dir_all(parent)
            .with_context(|| format!("could not create database directory {}", parent.display()))?;
    }
    Ok(())
}
