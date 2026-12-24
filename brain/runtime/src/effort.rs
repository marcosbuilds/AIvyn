use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, Debug, Default, Deserialize, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum EffortLevel {
    Low,
    #[default]
    Medium,
    High,
    Extra,
    Max,
}

impl EffortLevel {
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::Low => "low",
            Self::Medium => "medium",
            Self::High => "high",
            Self::Extra => "extra",
            Self::Max => "max",
        }
    }

    pub const fn profile(self) -> EffortProfile {
        match self {
            Self::Low => EffortProfile {
                memory_items: 3,
                execution_events: 8,
                max_output_tokens: 512,
                guidance: "Use the smallest sufficient response. For a simple request, answer directly; still respect evidence, privacy, and approval rules.",
            },
            Self::Medium => EffortProfile {
                memory_items: 6,
                execution_events: 16,
                max_output_tokens: 768,
                guidance: "Use standard care: identify the objective, constraints, relevant evidence, and unknowns; check the result before returning it.",
            },
            Self::High => EffortProfile {
                memory_items: 8,
                execution_events: 24,
                max_output_tokens: 1024,
                guidance: "Check relevant edge cases, alternatives, missing information, and consistency with retrieved evidence; return a concise result.",
            },
            Self::Extra => EffortProfile {
                memory_items: 10,
                execution_events: 28,
                max_output_tokens: 1536,
                guidance: "Cross-check assumptions, chronology, scope, and failure consequences. Ask only when the answer changes correctness, authorization, or strategy.",
            },
            Self::Max => EffortProfile {
                memory_items: 12,
                execution_events: 32,
                max_output_tokens: 2048,
                guidance: "Use the maximum configured context and output budget. Compare viable paths, test claims against evidence, and inspect edge cases and recovery while keeping the answer concise and stating uncertainty.",
            },
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct EffortProfile {
    pub memory_items: usize,
    pub execution_events: usize,
    pub max_output_tokens: u32,
    pub guidance: &'static str,
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn omitted_effort_defaults_to_medium() {
        let level = serde_json::from_str::<Option<EffortLevel>>("null")
            .expect("null is a valid absent optional field")
            .unwrap_or_default();
        assert_eq!(level, EffortLevel::Medium);
    }

    #[test]
    fn effort_profiles_have_strictly_increasing_budgets() {
        let profiles = [
            EffortLevel::Low.profile(),
            EffortLevel::Medium.profile(),
            EffortLevel::High.profile(),
            EffortLevel::Extra.profile(),
            EffortLevel::Max.profile(),
        ];
        for pair in profiles.windows(2) {
            assert!(pair[0].memory_items < pair[1].memory_items);
            assert!(pair[0].execution_events < pair[1].execution_events);
            assert!(pair[0].max_output_tokens < pair[1].max_output_tokens);
        }
        assert_eq!(EffortLevel::Medium.profile().memory_items, 6);
        assert_eq!(EffortLevel::Medium.profile().execution_events, 16);
        assert_eq!(EffortLevel::Medium.profile().max_output_tokens, 768);
    }

    #[test]
    fn effort_level_uses_the_public_lowercase_contract() -> Result<(), serde_json::Error> {
        for level in [
            EffortLevel::Low,
            EffortLevel::Medium,
            EffortLevel::High,
            EffortLevel::Extra,
            EffortLevel::Max,
        ] {
            let value = serde_json::to_string(&level)?;
            assert_eq!(serde_json::from_str::<EffortLevel>(&value)?, level);
            assert_eq!(value, format!("\"{}\"", level.as_str()));
        }
        assert!(serde_json::from_str::<EffortLevel>("\"extreme\"").is_err());
        Ok(())
    }
}
