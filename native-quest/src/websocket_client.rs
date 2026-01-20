/**
 * WebSocket Client
 *
 * Communicates with Python browser-use backend via WebSocket.
 */

use anyhow::Result;
use futures_util::{SinkExt, StreamExt};
use log::{info, warn, error};
use serde::{Deserialize, Serialize};
use tokio::net::TcpStream;
use tokio_tungstenite::{connect_async, MaybeTlsStream, WebSocketStream};
use tokio_tungstenite::tungstenite::Message;

use crate::gaze_tracker::{Element, GazeTracker};

#[derive(Debug, Serialize, Deserialize)]
#[serde(tag = "type")]
enum ClientMessage {
    GazeUpdate {
        x: f32,
        y: f32,
        element_index: Option<usize>,
    },
    Click {
        element_index: usize,
    },
    LabelClick {
        label: String,
        element_index: usize,
    },
}

#[derive(Debug, Serialize, Deserialize)]
#[serde(tag = "type")]
enum ServerMessage {
    ElementsUpdate {
        elements: Vec<Element>,
    },
    Config {
        pointer_size: usize,
        pointer_color: String,
        dwell_time: u64,
    },
}

pub struct WebSocketClient {
    ws_stream: WebSocketStream<MaybeTlsStream<TcpStream>>,
}

impl WebSocketClient {
    pub async fn new(url: &str) -> Result<Self> {
        info!("Connecting to backend at {}", url);

        let (ws_stream, _) = connect_async(url).await?;

        info!("Connected to backend");

        Ok(Self { ws_stream })
    }

    /// Send gaze update to backend
    pub async fn send_gaze_update(&mut self, gaze_tracker: &GazeTracker) -> Result<()> {
        let message = ClientMessage::GazeUpdate {
            x: gaze_tracker.smoothed_gaze_pos.x,
            y: gaze_tracker.smoothed_gaze_pos.y,
            element_index: gaze_tracker.current_element,
        };

        let json = serde_json::to_string(&message)?;
        self.ws_stream.send(Message::Text(json)).await?;

        Ok(())
    }

    /// Send click event to backend
    pub async fn send_click(&mut self, element_index: usize) -> Result<()> {
        let message = ClientMessage::Click { element_index };

        let json = serde_json::to_string(&message)?;
        self.ws_stream.send(Message::Text(json)).await?;

        info!("Sent click for element {}", element_index);

        Ok(())
    }

    /// Send label click event to backend
    pub async fn send_label_click(&mut self, label: String, element_index: usize) -> Result<()> {
        let message = ClientMessage::LabelClick {
            label,
            element_index,
        };

        let json = serde_json::to_string(&message)?;
        self.ws_stream.send(Message::Text(json)).await?;

        info!("Sent label click for element {}", element_index);

        Ok(())
    }

    /// Receive elements update from backend
    pub async fn receive_elements(&mut self) -> Result<Option<Vec<Element>>> {
        // Non-blocking receive
        match self.ws_stream.try_next() {
            Ok(Some(msg)) => match msg {
                Message::Text(text) => {
                    let server_msg: ServerMessage = serde_json::from_str(&text)?;

                    match server_msg {
                        ServerMessage::ElementsUpdate { elements } => {
                            info!("Received {} elements", elements.len());
                            Ok(Some(elements))
                        }
                        ServerMessage::Config { .. } => {
                            // Config updates handled separately
                            Ok(None)
                        }
                    }
                }
                Message::Close(_) => {
                    warn!("WebSocket closed by server");
                    Ok(None)
                }
                _ => Ok(None),
            },
            Ok(None) => Ok(None),
            Err(e) => {
                error!("WebSocket error: {}", e);
                Err(anyhow::anyhow!("WebSocket error: {}", e))
            }
        }
    }
}
