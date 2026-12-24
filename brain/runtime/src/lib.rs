pub mod config;
pub mod effort;
pub mod events;
pub mod memory;
pub mod model;
pub mod provider;
pub mod session;
pub mod skills;

pub const RUNTIME_VERSION: &str = env!("CARGO_PKG_VERSION");
pub const MODEL_ID: &str = "loran";
pub const FIRST_MODEL_NAME: &str = "Loran";

pub fn model_manifest() -> &'static str {
    include_str!("../model.json")
}
