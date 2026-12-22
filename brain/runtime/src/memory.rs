use std::collections::HashMap;
use std::path::Path;
use std::time::{SystemTime, UNIX_EPOCH};

use anyhow::{Context, Result, bail, ensure};
use hnsw_rs::prelude::{DistCosine, Hnsw};
use rusqlite::{Connection, OptionalExtension, params};
use serde::{Deserialize, Serialize};

use crate::config::ensure_parent;

const INDEX_NEIGHBORHOOD: usize = 32;
const INDEX_EXTRA_CAPACITY: usize = 128;
const RECENT_MEMORY_HALF_LIFE_DAYS: f64 = 30.0;

#[derive(Clone, Debug, Hash, PartialEq, Eq, Serialize, Deserialize)]
#[serde(tag = "layer", rename_all = "snake_case")]
pub enum MemoryScope {
    General {
        environment_id: String,
    },
    Personal {
        environment_id: String,
        owner_id: String,
    },
}

impl MemoryScope {
    pub fn general(environment_id: impl Into<String>) -> Self {
        Self::General {
            environment_id: environment_id.into(),
        }
    }

    pub fn personal(environment_id: impl Into<String>, owner_id: impl Into<String>) -> Self {
        Self::Personal {
            environment_id: environment_id.into(),
            owner_id: owner_id.into(),
        }
    }

    fn parts(&self) -> (&str, &'static str, Option<&str>) {
        match self {
            Self::General { environment_id } => (environment_id, "general", None),
            Self::Personal {
                environment_id,
                owner_id,
            } => (environment_id, "personal", Some(owner_id)),
        }
    }

    fn validate(&self) -> Result<()> {
        let (environment_id, _, owner_id) = self.parts();
        validate_scope_id("environment_id", environment_id)?;
        if let Some(owner_id) = owner_id {
            validate_scope_id("owner_id", owner_id)?;
        }
        Ok(())
    }
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum MemoryKind {
    Fact,
    Preference,
    Episode,
    Goal,
    Skill,
    Correction,
}

impl MemoryKind {
    fn as_str(self) -> &'static str {
        match self {
            Self::Fact => "fact",
            Self::Preference => "preference",
            Self::Episode => "episode",
            Self::Goal => "goal",
            Self::Skill => "skill",
            Self::Correction => "correction",
        }
    }

    fn parse(value: &str) -> Result<Self> {
        match value {
            "fact" => Ok(Self::Fact),
            "preference" => Ok(Self::Preference),
            "episode" => Ok(Self::Episode),
            "goal" => Ok(Self::Goal),
            "skill" => Ok(Self::Skill),
            "correction" => Ok(Self::Correction),
            _ => bail!("unknown memory kind: {value}"),
        }
    }
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum MemoryPrivacy {
    LocalOnly,
    RemoteAllowed,
}

impl MemoryPrivacy {
    fn as_str(self) -> &'static str {
        match self {
            Self::LocalOnly => "local_only",
            Self::RemoteAllowed => "remote_allowed",
        }
    }

    fn parse(value: &str) -> Result<Self> {
        match value {
            "local_only" => Ok(Self::LocalOnly),
            "remote_allowed" => Ok(Self::RemoteAllowed),
            _ => bail!("unknown memory privacy: {value}"),
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum RecallBoundary {
    Local,
    Remote,
}

#[derive(Clone, Debug)]
pub struct MemoryInput {
    pub kind: MemoryKind,
    pub content: String,
    pub source_ref: Option<String>,
    pub confidence: f32,
    pub importance: f32,
    pub privacy: MemoryPrivacy,
}

#[derive(Clone, Debug, Serialize)]
pub struct MemoryRecord {
    pub id: i64,
    pub scope: MemoryScope,
    pub kind: MemoryKind,
    pub content: String,
    pub source_ref: Option<String>,
    pub confidence: f32,
    pub importance: f32,
    pub privacy: MemoryPrivacy,
    pub created_at: i64,
    pub last_accessed_at: Option<i64>,
    pub access_count: u64,
}

#[derive(Clone, Debug, Serialize)]
pub struct RecallHit {
    pub memory: MemoryRecord,
    pub semantic_score: f32,
    pub activation_score: f32,
}

struct MemoryIndex {
    hnsw: Hnsw<'static, f32, DistCosine>,
    indexed_count: usize,
    capacity: usize,
}

pub struct MemoryStore {
    connection: Connection,
    indexes: HashMap<MemoryScope, MemoryIndex>,
}

impl MemoryStore {
    pub fn open(path: impl AsRef<Path>) -> Result<Self> {
        let path = path.as_ref();
        ensure_parent(path)?;
        let connection = Connection::open(path)
            .with_context(|| format!("could not open memory database {}", path.display()))?;
        Self::from_connection(connection)
    }

    pub fn in_memory() -> Result<Self> {
        Self::from_connection(Connection::open_in_memory()?)
    }

    fn from_connection(connection: Connection) -> Result<Self> {
        connection.busy_timeout(std::time::Duration::from_secs(3))?;
        connection.execute_batch(
            "PRAGMA foreign_keys = ON;
             PRAGMA journal_mode = WAL;
             PRAGMA synchronous = NORMAL;
             CREATE TABLE IF NOT EXISTS memory_items (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 environment_id TEXT NOT NULL,
                 layer TEXT NOT NULL CHECK(layer IN ('general', 'personal')),
                 owner_id TEXT,
                 kind TEXT NOT NULL,
                 content TEXT NOT NULL,
                 source_ref TEXT,
                 confidence REAL NOT NULL CHECK(confidence >= 0.0 AND confidence <= 1.0),
                 importance REAL NOT NULL CHECK(importance >= 0.0 AND importance <= 1.0),
                 privacy TEXT NOT NULL CHECK(privacy IN ('local_only', 'remote_allowed')),
                 created_at INTEGER NOT NULL,
                 last_accessed_at INTEGER,
                 access_count INTEGER NOT NULL DEFAULT 0,
                 embedding BLOB NOT NULL,
                 CHECK((layer = 'general' AND owner_id IS NULL) OR (layer = 'personal' AND owner_id IS NOT NULL))
             );
             CREATE INDEX IF NOT EXISTS memory_scope_recent
                 ON memory_items(environment_id, layer, owner_id, created_at DESC);
             CREATE INDEX IF NOT EXISTS memory_scope_kind
                 ON memory_items(environment_id, layer, owner_id, kind);",
        )?;
        Ok(Self {
            connection,
            indexes: HashMap::new(),
        })
    }

    pub fn remember(
        &mut self,
        scope: MemoryScope,
        input: MemoryInput,
        embedding: &[f32],
    ) -> Result<i64> {
        scope.validate()?;
        validate_embedding(embedding)?;
        ensure!(
            !input.content.trim().is_empty(),
            "memory content cannot be empty"
        );
        ensure!(
            input.content.len() <= 64_000,
            "memory content exceeds 64 KB"
        );
        ensure!(
            input.confidence.is_finite() && (0.0..=1.0).contains(&input.confidence),
            "confidence must be between 0 and 1"
        );
        ensure!(
            input.importance.is_finite() && (0.0..=1.0).contains(&input.importance),
            "importance must be between 0 and 1"
        );
        if let Some(source_ref) = &input.source_ref {
            ensure!(source_ref.len() <= 512, "source_ref exceeds 512 bytes");
        }

        let (environment_id, layer, owner_id) = scope.parts();
        self.connection.execute(
            "INSERT INTO memory_items(environment_id, layer, owner_id, kind, content, source_ref,
                 confidence, importance, privacy, created_at, embedding)
             VALUES(?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?10, ?11)",
            params![
                environment_id,
                layer,
                owner_id,
                input.kind.as_str(),
                input.content.trim(),
                input.source_ref,
                input.confidence,
                input.importance,
                input.privacy.as_str(),
                unix_now(),
                encode_embedding(embedding),
            ],
        )?;
        let id = self.connection.last_insert_rowid();

        if let Some(index) = self.indexes.get_mut(&scope) {
            if index.indexed_count >= index.capacity {
                self.rebuild_index(&scope)?;
            } else {
                index.hnsw.insert((embedding, id as usize));
                index.indexed_count += 1;
            }
        }
        Ok(id)
    }

    pub fn recall(
        &mut self,
        environment_id: &str,
        owner_id: &str,
        query_embedding: &[f32],
        limit: usize,
        boundary: RecallBoundary,
    ) -> Result<Vec<RecallHit>> {
        validate_scope_id("environment_id", environment_id)?;
        validate_scope_id("owner_id", owner_id)?;
        validate_embedding(query_embedding)?;
        ensure!(limit <= 100, "recall limit cannot exceed 100");
        if limit == 0 {
            return Ok(Vec::new());
        }

        let scopes = [
            MemoryScope::general(environment_id),
            MemoryScope::personal(environment_id, owner_id),
        ];
        let mut candidates = Vec::new();
        for scope in scopes {
            self.ensure_index(&scope)?;
            let Some(index) = self.indexes.get(&scope) else {
                continue;
            };
            if index.indexed_count == 0 {
                continue;
            }
            let nearest = limit
                .saturating_mul(8)
                .max(INDEX_NEIGHBORHOOD)
                .min(index.indexed_count);
            let neighbors =
                index
                    .hnsw
                    .search(query_embedding, nearest, nearest.max(INDEX_NEIGHBORHOOD));
            for neighbor in neighbors {
                let Some(memory) = self.load_record(neighbor.d_id as i64)? else {
                    continue;
                };
                if boundary == RecallBoundary::Remote && memory.privacy == MemoryPrivacy::LocalOnly
                {
                    continue;
                }
                if memory.scope != scope {
                    continue;
                }
                let semantic_score = (1.0_f32 - neighbor.distance).clamp(-1.0, 1.0);
                if semantic_score < 0.15 {
                    continue;
                }
                let age_days =
                    (unix_now().saturating_sub(memory.created_at).max(0) as f64) / 86_400.0;
                let recency = 2_f64.powf(-age_days / RECENT_MEMORY_HALF_LIFE_DAYS) as f32;
                let activation_score =
                    semantic_score * 0.84 + recency * 0.10 + memory.importance * 0.06;
                candidates.push(RecallHit {
                    memory,
                    semantic_score,
                    activation_score,
                });
            }
        }

        candidates.sort_by(|left, right| {
            right
                .activation_score
                .total_cmp(&left.activation_score)
                .then_with(|| right.memory.created_at.cmp(&left.memory.created_at))
                .then_with(|| left.memory.id.cmp(&right.memory.id))
        });
        candidates.truncate(limit);
        let accessed_at = unix_now();
        for hit in &mut candidates {
            self.connection.execute(
                "UPDATE memory_items SET access_count = access_count + 1, last_accessed_at = ?1 WHERE id = ?2",
                params![accessed_at, hit.memory.id],
            )?;
            hit.memory.last_accessed_at = Some(accessed_at);
            hit.memory.access_count += 1;
        }
        Ok(candidates)
    }

    pub fn forget(&mut self, scope: &MemoryScope, id: i64) -> Result<bool> {
        scope.validate()?;
        let (environment_id, layer, owner_id) = scope.parts();
        let deleted = self.connection.execute(
            "DELETE FROM memory_items WHERE id = ?1 AND environment_id = ?2 AND layer = ?3 AND owner_id IS ?4",
            params![id, environment_id, layer, owner_id],
        )?;
        if deleted > 0 && self.indexes.contains_key(scope) {
            self.rebuild_index(scope)?;
        }
        Ok(deleted > 0)
    }

    pub fn counts(&self, environment_id: &str, owner_id: &str) -> Result<(u64, u64)> {
        let general: u64 = self.connection.query_row(
            "SELECT count(*) FROM memory_items WHERE environment_id = ?1 AND layer = 'general'",
            [environment_id],
            |row| row.get::<_, i64>(0).map(|value| value.max(0) as u64),
        )?;
        let personal: u64 = self.connection.query_row(
            "SELECT count(*) FROM memory_items WHERE environment_id = ?1 AND layer = 'personal' AND owner_id = ?2",
            params![environment_id, owner_id],
            |row| row.get::<_, i64>(0).map(|value| value.max(0) as u64),
        )?;
        Ok((general, personal))
    }

    fn ensure_index(&mut self, scope: &MemoryScope) -> Result<()> {
        if !self.indexes.contains_key(scope) {
            let index = self.build_index(scope)?;
            self.indexes.insert(scope.clone(), index);
        }
        Ok(())
    }

    fn rebuild_index(&mut self, scope: &MemoryScope) -> Result<()> {
        let index = self.build_index(scope)?;
        self.indexes.insert(scope.clone(), index);
        Ok(())
    }

    fn build_index(&self, scope: &MemoryScope) -> Result<MemoryIndex> {
        let (environment_id, layer, owner_id) = scope.parts();
        let mut statement = self.connection.prepare(
            "SELECT id, embedding FROM memory_items
             WHERE environment_id = ?1 AND layer = ?2 AND owner_id IS ?3 ORDER BY id",
        )?;
        let rows = statement.query_map(params![environment_id, layer, owner_id], |row| {
            Ok((row.get::<_, i64>(0)?, row.get::<_, Vec<u8>>(1)?))
        })?;
        let mut vectors = Vec::new();
        for row in rows {
            let (id, bytes) = row?;
            vectors.push((id, decode_embedding(&bytes)?));
        }

        let capacity = vectors
            .len()
            .saturating_add(INDEX_EXTRA_CAPACITY)
            .max(INDEX_EXTRA_CAPACITY);
        let hnsw = Hnsw::new(16, capacity, 16, 100, DistCosine {});
        for (id, embedding) in &vectors {
            hnsw.insert((embedding, *id as usize));
        }
        Ok(MemoryIndex {
            hnsw,
            indexed_count: vectors.len(),
            capacity,
        })
    }

    fn load_record(&self, id: i64) -> Result<Option<MemoryRecord>> {
        self.connection
            .query_row(
                "SELECT id, environment_id, layer, owner_id, kind, content, source_ref, confidence,
                    importance, privacy, created_at, last_accessed_at, access_count
             FROM memory_items WHERE id = ?1",
                [id],
                |row| {
                    let environment_id: String = row.get(1)?;
                    let layer: String = row.get(2)?;
                    let owner_id: Option<String> = row.get(3)?;
                    let scope = match (layer.as_str(), owner_id) {
                        ("general", None) => MemoryScope::general(environment_id),
                        ("personal", Some(owner_id)) => {
                            MemoryScope::personal(environment_id, owner_id)
                        }
                        _ => return Err(rusqlite::Error::InvalidQuery),
                    };
                    let kind = MemoryKind::parse(&row.get::<_, String>(4)?)
                        .map_err(|_| rusqlite::Error::InvalidQuery)?;
                    let privacy = MemoryPrivacy::parse(&row.get::<_, String>(9)?)
                        .map_err(|_| rusqlite::Error::InvalidQuery)?;
                    Ok(MemoryRecord {
                        id: row.get(0)?,
                        scope,
                        kind,
                        content: row.get(5)?,
                        source_ref: row.get(6)?,
                        confidence: row.get(7)?,
                        importance: row.get(8)?,
                        privacy,
                        created_at: row.get(10)?,
                        last_accessed_at: row.get(11)?,
                        access_count: row.get::<_, i64>(12)?.max(0) as u64,
                    })
                },
            )
            .optional()
            .map_err(Into::into)
    }
}

fn encode_embedding(embedding: &[f32]) -> Vec<u8> {
    embedding
        .iter()
        .flat_map(|value| value.to_le_bytes())
        .collect()
}

fn decode_embedding(bytes: &[u8]) -> Result<Vec<f32>> {
    ensure!(
        bytes.len() % 4 == 0,
        "stored embedding has an invalid byte length"
    );
    let vector = bytes
        .chunks_exact(4)
        .map(|chunk| f32::from_le_bytes([chunk[0], chunk[1], chunk[2], chunk[3]]))
        .collect::<Vec<_>>();
    validate_embedding(&vector)?;
    Ok(vector)
}

fn validate_embedding(embedding: &[f32]) -> Result<()> {
    ensure!(!embedding.is_empty(), "embedding cannot be empty");
    ensure!(
        embedding.iter().all(|value| value.is_finite()),
        "embedding contains non-finite values"
    );
    ensure!(
        embedding.iter().any(|value| value.abs() > f32::EPSILON),
        "embedding cannot be zero"
    );
    Ok(())
}

fn validate_scope_id(name: &str, value: &str) -> Result<()> {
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

fn unix_now() -> i64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|duration| duration.as_secs().min(i64::MAX as u64) as i64)
        .unwrap_or_default()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn input(content: &str, privacy: MemoryPrivacy) -> MemoryInput {
        MemoryInput {
            kind: MemoryKind::Fact,
            content: content.into(),
            source_ref: Some("test".into()),
            confidence: 1.0,
            importance: 0.5,
            privacy,
        }
    }

    #[test]
    fn general_and_personal_memory_are_isolated_and_semantically_indexed() -> Result<()> {
        let mut store = MemoryStore::in_memory()?;
        store.remember(
            MemoryScope::general("lab"),
            input("The project uses a Rust core", MemoryPrivacy::RemoteAllowed),
            &[1.0, 0.0, 0.0],
        )?;
        store.remember(
            MemoryScope::personal("lab", "marcos"),
            input(
                "The user prefers concise Portuguese answers",
                MemoryPrivacy::RemoteAllowed,
            ),
            &[0.95, 0.05, 0.0],
        )?;
        store.remember(
            MemoryScope::personal("lab", "another-user"),
            input("Private unrelated note", MemoryPrivacy::RemoteAllowed),
            &[0.99, 0.0, 0.0],
        )?;

        let hits = store.recall("lab", "marcos", &[1.0, 0.0, 0.0], 5, RecallBoundary::Local)?;
        assert_eq!(hits.len(), 2);
        assert!(
            hits.iter()
                .all(|hit| hit.memory.content != "Private unrelated note")
        );
        assert!(
            hits.iter()
                .any(|hit| matches!(hit.memory.scope, MemoryScope::General { .. }))
        );
        assert!(
            hits.iter()
                .any(|hit| matches!(hit.memory.scope, MemoryScope::Personal { .. }))
        );
        Ok(())
    }

    #[test]
    fn remote_recall_filters_local_only_memory() -> Result<()> {
        let mut store = MemoryStore::in_memory()?;
        store.remember(
            MemoryScope::personal("lab", "marcos"),
            input("Local private memory", MemoryPrivacy::LocalOnly),
            &[1.0, 0.0],
        )?;
        store.remember(
            MemoryScope::personal("lab", "marcos"),
            input("Approved remote memory", MemoryPrivacy::RemoteAllowed),
            &[0.99, 0.01],
        )?;
        let hits = store.recall("lab", "marcos", &[1.0, 0.0], 5, RecallBoundary::Remote)?;
        assert_eq!(hits.len(), 1);
        assert_eq!(hits[0].memory.content, "Approved remote memory");
        Ok(())
    }

    #[test]
    fn forgetting_rebuilds_the_scope_index() -> Result<()> {
        let mut store = MemoryStore::in_memory()?;
        let scope = MemoryScope::personal("lab", "marcos");
        let id = store.remember(
            scope.clone(),
            input("Forget me", MemoryPrivacy::LocalOnly),
            &[1.0, 0.0],
        )?;
        assert_eq!(
            store
                .recall("lab", "marcos", &[1.0, 0.0], 1, RecallBoundary::Local)?
                .len(),
            1
        );
        assert!(store.forget(&scope, id)?);
        assert!(
            store
                .recall("lab", "marcos", &[1.0, 0.0], 1, RecallBoundary::Local)?
                .is_empty()
        );
        Ok(())
    }

    #[test]
    fn memory_survives_reopening_a_database() -> Result<()> {
        let unique = format!("brain-memory-{}-{}.sqlite3", std::process::id(), unix_now());
        let path = std::env::temp_dir().join(unique);
        {
            let mut store = MemoryStore::open(&path)?;
            store.remember(
                MemoryScope::personal("lab", "marcos"),
                input("Persisted memory", MemoryPrivacy::LocalOnly),
                &[0.0, 1.0],
            )?;
        }
        {
            let mut store = MemoryStore::open(&path)?;
            let hits = store.recall("lab", "marcos", &[0.0, 1.0], 1, RecallBoundary::Local)?;
            assert_eq!(hits[0].memory.content, "Persisted memory");
        }
        let _ = std::fs::remove_file(&path);
        Ok(())
    }
}
