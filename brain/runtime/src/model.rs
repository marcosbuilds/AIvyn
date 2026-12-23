use std::path::{Path, PathBuf};

use anyhow::{Context, Result, ensure};
use fastembed::{InitOptionsUserDefined, TextEmbedding, TokenizerFiles, UserDefinedEmbeddingModel};
use serde::Serialize;
use sha2::{Digest, Sha256};

const MODEL_ONNX_SHA256: &str = "634d0f66c29dc934c8fa72b8a4fe91dd4d420a22f1d82a241058d4316e659a99";
const TOKENIZER_SHA256: &str = "fa685fc160bbdbab64058d4fc91b60e62d207e8dc60b9af5c002c5ab946ded00";

#[derive(Clone, Debug, Serialize)]
pub struct EmbeddingIdentity {
    pub model: &'static str,
    pub revision: &'static str,
    pub dimensions: usize,
    pub execution: &'static str,
    pub model_dir: PathBuf,
}

pub struct LocalEmbedder {
    model: TextEmbedding,
    identity: EmbeddingIdentity,
}

impl LocalEmbedder {
    pub fn load(model_dir: impl AsRef<Path>) -> Result<Self> {
        let model_dir = model_dir.as_ref();
        let onnx_path = model_dir.join("model_optimized.onnx");
        let tokenizer_path = model_dir.join("tokenizer.json");
        verify_sha256(&onnx_path, MODEL_ONNX_SHA256)?;
        verify_sha256(&tokenizer_path, TOKENIZER_SHA256)?;
        let user_model = UserDefinedEmbeddingModel::new(
            std::fs::read(&onnx_path)
                .with_context(|| format!("could not read {}", onnx_path.display()))?,
            TokenizerFiles {
                tokenizer_file: std::fs::read(&tokenizer_path)?,
                config_file: std::fs::read(model_dir.join("config.json"))?,
                special_tokens_map_file: std::fs::read(model_dir.join("special_tokens_map.json"))?,
                tokenizer_config_file: std::fs::read(model_dir.join("tokenizer_config.json"))?,
            },
        );
        let model =
            TextEmbedding::try_new_from_user_defined(user_model, InitOptionsUserDefined::default())
                .context("could not load the pinned local multilingual embedding model")?;
        Ok(Self {
            model,
            identity: EmbeddingIdentity {
                model: "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
                revision: "faf4aa4225822f3bc6376869cb1164e8e3feedd0",
                dimensions: 384,
                execution: "onnx-cpu-local",
                model_dir: model_dir.to_path_buf(),
            },
        })
    }

    pub fn identity(&self) -> &EmbeddingIdentity {
        &self.identity
    }

    pub fn encode(&mut self, text: &str) -> Result<Vec<f32>> {
        let mut vectors = self.model.embed([text], Some(1))?;
        ensure!(
            vectors.len() == 1,
            "embedding model returned an unexpected batch size"
        );
        let vector = vectors.remove(0);
        ensure!(
            vector.len() == self.identity.dimensions,
            "embedding has an unexpected dimension"
        );
        ensure!(
            vector.iter().all(|value| value.is_finite()),
            "embedding contains non-finite values"
        );
        Ok(vector)
    }

    pub fn encode_batch(&mut self, texts: &[String]) -> Result<Vec<Vec<f32>>> {
        if texts.is_empty() {
            return Ok(Vec::new());
        }
        let vectors = self.model.embed(texts, Some(32))?;
        ensure!(
            vectors.len() == texts.len(),
            "embedding model returned an unexpected batch size"
        );
        ensure!(
            vectors
                .iter()
                .all(|vector| vector.len() == self.identity.dimensions),
            "embedding has an unexpected dimension"
        );
        ensure!(
            vectors.iter().flatten().all(|value| value.is_finite()),
            "embedding contains non-finite values"
        );
        Ok(vectors)
    }
}

fn verify_sha256(path: &Path, expected: &str) -> Result<()> {
    let bytes =
        std::fs::read(path).with_context(|| format!("missing model file {}", path.display()))?;
    let digest = format!("{:x}", Sha256::digest(&bytes));
    ensure!(
        digest == expected,
        "model artifact checksum mismatch: {}",
        path.display()
    );
    Ok(())
}
