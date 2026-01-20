/**
 * Native Quest Gaze Tracking for Browser-Use
 *
 * This native application runs directly on Meta Quest 3/Pro hardware,
 * providing low-latency gaze tracking with direct access to eye tracking
 * sensors and optimized rendering.
 *
 * Features:
 * - Native OpenXR integration
 * - Direct eye tracking (Quest Pro) / head tracking (Quest 3)
 * - Hardware-accelerated rendering
 * - WebSocket communication with Python backend
 * - Hunt-and-peck labeling
 * - Vimium-style navigation
 */

use anyhow::Result;
use log::{info, warn, error};

#[cfg(target_os = "android")]
use ndk_glue;

mod openxr_session;
mod gaze_tracker;
mod renderer;
mod websocket_client;
mod ui;
mod config;

use openxr_session::OpenXRSession;
use gaze_tracker::GazeTracker;
use renderer::Renderer;
use websocket_client::WebSocketClient;
use config::Config;

/// Main application state
pub struct QuestApp {
    xr_session: OpenXRSession,
    gaze_tracker: GazeTracker,
    renderer: Renderer,
    ws_client: WebSocketClient,
    config: Config,
}

impl QuestApp {
    /// Initialize the Quest application
    pub async fn new(config: Config) -> Result<Self> {
        info!("Initializing Browser-Use Quest Native App");

        // Initialize OpenXR session
        let xr_session = OpenXRSession::new(&config)?;
        info!("OpenXR session initialized");

        // Initialize gaze tracker
        let gaze_tracker = GazeTracker::new(&config);
        info!("Gaze tracker initialized");

        // Initialize renderer
        let renderer = Renderer::new(&xr_session, &config)?;
        info!("Renderer initialized");

        // Connect to Python backend via WebSocket
        let ws_client = WebSocketClient::new(&config.backend_url).await?;
        info!("Connected to backend at {}", config.backend_url);

        Ok(Self {
            xr_session,
            gaze_tracker,
            renderer,
            ws_client,
            config,
        })
    }

    /// Main application loop
    pub async fn run(&mut self) -> Result<()> {
        info!("Starting main loop");

        loop {
            // Poll OpenXR events
            if let Some(event) = self.xr_session.poll_event()? {
                match event {
                    openxr_session::XREvent::SessionStateChanged(state) => {
                        info!("XR session state changed: {:?}", state);
                        if state == openxr::SessionState::STOPPING {
                            break;
                        }
                    }
                    openxr_session::XREvent::InstanceLossPending => {
                        warn!("XR instance loss pending");
                        break;
                    }
                }
            }

            // Wait for next frame
            let frame_state = self.xr_session.wait_frame()?;

            // Begin frame
            self.xr_session.begin_frame()?;

            // Update gaze tracking
            if let Some(gaze_data) = self.xr_session.get_gaze_data(&frame_state)? {
                self.gaze_tracker.update(gaze_data);

                // Send gaze data to backend
                self.ws_client.send_gaze_update(&self.gaze_tracker).await?;
            }

            // Get elements from backend
            if let Some(elements) = self.ws_client.receive_elements().await? {
                self.gaze_tracker.update_elements(elements);
            }

            // Handle input
            self.handle_input()?;

            // Render frame
            self.renderer.render(
                &self.xr_session,
                &frame_state,
                &self.gaze_tracker,
            )?;

            // End frame
            self.xr_session.end_frame(&frame_state)?;
        }

        info!("Main loop ended");
        Ok(())
    }

    /// Handle keyboard and controller input
    fn handle_input(&mut self) -> Result<()> {
        // Get controller input from OpenXR
        if let Some(input) = self.xr_session.get_input()? {
            self.gaze_tracker.handle_input(input);
        }

        Ok(())
    }
}

#[cfg(target_os = "android")]
#[ndk_glue::main(backtrace = "on", logger(level = "debug"))]
pub fn android_main() {
    info!("Browser-Use Quest Native - Android Entry Point");

    // Load configuration
    let config = Config::load_from_android().expect("Failed to load config");

    // Run async runtime
    let runtime = tokio::runtime::Runtime::new().expect("Failed to create runtime");

    runtime.block_on(async {
        let mut app = QuestApp::new(config).await.expect("Failed to initialize app");
        app.run().await.expect("Application error");
    });
}

#[cfg(not(target_os = "android"))]
fn main() -> Result<()> {
    env_logger::init();

    info!("Browser-Use Quest Native - Desktop Entry Point");
    info!("Note: This binary is meant to run on Meta Quest. For desktop testing, use the web version.");

    // Load configuration
    let config = Config::load()?;

    // Run async runtime
    let runtime = tokio::runtime::Runtime::new()?;

    runtime.block_on(async {
        let mut app = QuestApp::new(config).await?;
        app.run().await
    })
}
