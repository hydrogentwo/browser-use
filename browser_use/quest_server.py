"""
WebSocket Server for Native Quest Client

Provides WebSocket endpoint for the native Quest application to communicate
with the Python browser-use backend.

Usage:
    from browser_use.quest_server import QuestServer

    server = QuestServer(browser_context)
    await server.start()
"""

import asyncio
import json
import logging
from typing import Optional, Dict, Any, List
import websockets
from websockets.server import WebSocketServerProtocol

from browser_use.browser.context import BrowserContext

logger = logging.getLogger(__name__)


class QuestServer:
    """WebSocket server for native Quest client communication"""

    def __init__(
        self,
        browser_context: BrowserContext,
        host: str = "0.0.0.0",
        port: int = 8765,
    ):
        self.browser_context = browser_context
        self.host = host
        self.port = port
        self.clients: List[WebSocketServerProtocol] = []
        self.server: Optional[websockets.WebSocketServer] = None

        # Gaze state
        self.last_gaze_x: float = 0.0
        self.last_gaze_y: float = 0.0
        self.last_element_index: Optional[int] = None

    async def start(self):
        """Start the WebSocket server"""
        logger.info(f"Starting Quest WebSocket server on {self.host}:{self.port}")

        self.server = await websockets.serve(
            self.handle_client,
            self.host,
            self.port,
        )

        logger.info(f"✅ Quest server running on ws://{self.host}:{self.port}")
        logger.info("Waiting for Quest client to connect...")

        # Keep server running
        await asyncio.Future()  # Run forever

    async def handle_client(self, websocket: WebSocketServerProtocol):
        """Handle a connected Quest client"""
        client_addr = websocket.remote_address
        logger.info(f"🎮 Quest client connected from {client_addr}")

        self.clients.append(websocket)

        try:
            # Send initial configuration
            await self.send_config(websocket)

            # Send current elements
            await self.send_elements(websocket)

            # Handle messages from client
            async for message in websocket:
                await self.handle_message(websocket, message)

        except websockets.exceptions.ConnectionClosed:
            logger.info(f"Quest client {client_addr} disconnected")
        except Exception as e:
            logger.error(f"Error handling Quest client: {e}", exc_info=True)
        finally:
            self.clients.remove(websocket)

    async def handle_message(self, websocket: WebSocketServerProtocol, message: str):
        """Handle message from Quest client"""
        try:
            data = json.loads(message)
            msg_type = data.get("type")

            if msg_type == "GazeUpdate":
                await self.handle_gaze_update(data)

            elif msg_type == "Click":
                await self.handle_click(data)

            elif msg_type == "LabelClick":
                await self.handle_label_click(data)

            else:
                logger.warning(f"Unknown message type: {msg_type}")

        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON from client: {e}")
        except Exception as e:
            logger.error(f"Error handling message: {e}", exc_info=True)

    async def handle_gaze_update(self, data: Dict[str, Any]):
        """Handle gaze position update"""
        self.last_gaze_x = data.get("x", 0.0)
        self.last_gaze_y = data.get("y", 0.0)
        self.last_element_index = data.get("element_index")

        # Optionally log gaze data
        # logger.debug(f"Gaze: ({self.last_gaze_x:.1f}, {self.last_gaze_y:.1f}) Element: {self.last_element_index}")

    async def handle_click(self, data: Dict[str, Any]):
        """Handle element click from Quest"""
        element_index = data.get("element_index")

        if element_index is not None:
            logger.info(f"🖱️  Quest clicked element {element_index}")

            # Get element and click it
            try:
                selector_map = await self.browser_context.get_selector_map()
                if element_index in selector_map:
                    element_node = selector_map[element_index]
                    await self.browser_context._click_element_node(element_node)
                    logger.info(f"✅ Clicked element {element_index}")
                else:
                    logger.warning(f"Element {element_index} not found in selector map")
            except Exception as e:
                logger.error(f"Error clicking element: {e}", exc_info=True)

    async def handle_label_click(self, data: Dict[str, Any]):
        """Handle labeled element click"""
        label = data.get("label")
        element_index = data.get("element_index")

        logger.info(f"🔤 Quest clicked label '{label}' (element {element_index})")

        await self.handle_click({"element_index": element_index})

    async def send_config(self, websocket: WebSocketServerProtocol):
        """Send configuration to Quest client"""
        config = {
            "type": "Config",
            "pointer_size": 25,
            "pointer_color": "#00ff00",
            "dwell_time": 1500,
        }

        await websocket.send(json.dumps(config))
        logger.debug("Sent config to Quest client")

    async def send_elements(self, websocket: WebSocketServerProtocol):
        """Send current page elements to Quest client"""
        try:
            # Get DOM state
            dom_state = await self.browser_context.get_state()

            # Extract elements
            elements = []
            for index, node in dom_state.selector_map.items():
                if node.viewport_coordinates:
                    coords = node.viewport_coordinates
                    elements.append({
                        "index": index,
                        "x": coords.center.x,
                        "y": coords.center.y,
                        "width": coords.width,
                        "height": coords.height,
                        "tag": node.tag_name,
                        "text": node.get_all_text_till_next_clickable_element()[:100],
                    })

            message = {
                "type": "ElementsUpdate",
                "elements": elements,
            }

            await websocket.send(json.dumps(message))
            logger.info(f"📤 Sent {len(elements)} elements to Quest client")

        except Exception as e:
            logger.error(f"Error sending elements: {e}", exc_info=True)

    async def broadcast_elements(self):
        """Broadcast elements update to all connected clients"""
        if not self.clients:
            return

        for client in self.clients:
            try:
                await self.send_elements(client)
            except Exception as e:
                logger.error(f"Error broadcasting to client: {e}")

    def stop(self):
        """Stop the WebSocket server"""
        if self.server:
            self.server.close()
            logger.info("Quest server stopped")


async def start_quest_server(browser_context: BrowserContext, host: str = "0.0.0.0", port: int = 8765):
    """
    Convenience function to start Quest server.

    Args:
        browser_context: BrowserContext instance
        host: Host to bind to (default: 0.0.0.0 for all interfaces)
        port: Port to listen on (default: 8765)

    Example:
        async with await browser.new_context() as context:
            server_task = asyncio.create_task(start_quest_server(context))
            # Your automation code here
            await server_task
    """
    server = QuestServer(browser_context, host, port)
    await server.start()
