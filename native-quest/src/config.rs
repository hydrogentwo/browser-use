/**
 * Configuration
 *
 * App configuration loaded from JSON or environment.
 */

use serde::{Deserialize, Serialize};
use std::fs;
use anyhow::Result;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Config {
    // Backend connection
    pub backend_url: String,

    // Pointer appearance
    pub pointer_size: usize,
    pub pointer_color: String,
    pub pointer_opacity: f32,

    // Behavior
    pub dwell_click_enabled: bool,
    pub dwell_time: u64,
    pub smoothing: f32,

    // Hunt-and-peck
    pub selection_box_size: f32,
    pub selection_box_color: String,

    // OpenXR
    pub enable_eye_tracking: bool,
}

impl Default for Config {
    fn default() -> Self {
        Self {
            backend_url: "ws://192.168.1.100:8765".to_string(),
            pointer_size: 25,
            pointer_color: "#00ff00".to_string(),
            pointer_opacity: 0.8,
            dwell_click_enabled: false,
            dwell_time: 1500,
            smoothing: 0.3,
            selection_box_size: 200.0,
            selection_box_color: "#ff6600".to_string(),
            enable_eye_tracking: true,
        }
    }
}

impl Config {
    /// Load config from file
    pub fn load() -> Result<Self> {
        if let Ok(contents) = fs::read_to_string("config.json") {
            let config: Config = serde_json::from_str(&contents)?;
            Ok(config)
        } else {
            // Return default config
            Ok(Config::default())
        }
    }

    /// Load config on Android (from assets)
    #[cfg(target_os = "android")]
    pub fn load_from_android() -> Result<Self> {
        use ndk::asset::AssetManager;

        // Try to load from assets
        // For now, return default
        Ok(Config::default())
    }

    /// Save config to file
    pub fn save(&self) -> Result<()> {
        let json = serde_json::to_string_pretty(self)?;
        fs::write("config.json", json)?;
        Ok(())
    }
}
