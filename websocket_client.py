"""
WebSocket client for receiving flightplan data from PTFS ATC24.
"""

import asyncio
import json
import logging
import websockets
from typing import Callable, Optional
from websockets.exceptions import ConnectionClosed, InvalidURI, WebSocketException

class WebSocketClient:
    """WebSocket client for PTFS ATC24 flightplan data."""
    
    def __init__(self, url: str, data_callback: Callable, reconnect_delay: int = 5):
        """Initialize WebSocket client.
        
        Args:
            url: WebSocket server URL
            data_callback: Async callback function for received data
            reconnect_delay: Delay in seconds between reconnection attempts
        """
        self.url = url
        self.data_callback = data_callback
        self.reconnect_delay = reconnect_delay
        self.websocket: Optional[websockets.WebSocketServerProtocol] = None
        self.connected = False
        self.reconnecting = False
        self.should_reconnect = True
        self.logger = logging.getLogger(__name__)
        
    async def connect(self):
        """Establish WebSocket connection."""
        if self.connected or self.reconnecting:
            return
        
        try:
            self.logger.info(f"Connecting to WebSocket: {self.url}")
            self.websocket = await websockets.connect(
                self.url,
                ping_interval=20,
                ping_timeout=10,
                close_timeout=10
            )
            self.connected = True
            self.logger.info("WebSocket connected successfully")
            
            # Start listening for messages
            asyncio.create_task(self._listen())
            
        except InvalidURI:
            self.logger.error(f"Invalid WebSocket URL: {self.url}")
            raise
        except Exception as e:
            self.logger.error(f"Failed to connect to WebSocket: {e}")
            if self.should_reconnect:
                await self._schedule_reconnect()
            raise
    
    async def disconnect(self):
        """Disconnect from WebSocket server."""
        self.should_reconnect = False
        self.connected = False
        
        if self.websocket:
            try:
                await self.websocket.close()
                self.logger.info("WebSocket disconnected")
            except Exception as e:
                self.logger.error(f"Error during WebSocket disconnect: {e}")
        
        self.websocket = None
    
    async def reconnect(self):
        """Reconnect to WebSocket server."""
        if self.reconnecting:
            return
        
        self.reconnecting = True
        await self.disconnect()
        
        try:
            await asyncio.sleep(self.reconnect_delay)
            await self.connect()
        except Exception as e:
            self.logger.error(f"Reconnection failed: {e}")
        finally:
            self.reconnecting = False
    
    async def _listen(self):
        """Listen for incoming WebSocket messages."""
        try:
            async for message in self.websocket:
                try:
                    # Parse JSON message
                    data = json.loads(message)
                    
                    # Debug logging to see what data is coming through
                    self.logger.debug(f"Received WebSocket data type: {type(data)}")
                    
                    # Call the data callback
                    if self.data_callback:
                        await self.data_callback(data)
                        
                except json.JSONDecodeError as e:
                    self.logger.warning(f"Received invalid JSON: {e}")
                except Exception as e:
                    self.logger.error(f"Error processing message: {e}")
                    
        except ConnectionClosed:
            self.logger.warning("WebSocket connection closed")
            self.connected = False
            if self.should_reconnect:
                await self._schedule_reconnect()
        except WebSocketException as e:
            self.logger.error(f"WebSocket error: {e}")
            self.connected = False
            if self.should_reconnect:
                await self._schedule_reconnect()
        except Exception as e:
            self.logger.error(f"Unexpected error in WebSocket listener: {e}")
            self.connected = False
            if self.should_reconnect:
                await self._schedule_reconnect()
    
    async def _schedule_reconnect(self):
        """Schedule a reconnection attempt."""
        if not self.should_reconnect or self.reconnecting:
            return
        
        self.logger.info(f"Scheduling reconnection in {self.reconnect_delay} seconds...")
        await asyncio.sleep(self.reconnect_delay)
        
        if self.should_reconnect and not self.connected:
            asyncio.create_task(self.reconnect())
    
    async def send(self, data: dict):
        """Send data through WebSocket connection.
        
        Args:
            data: Dictionary to send as JSON
        """
        if not self.connected or not self.websocket:
            raise ConnectionError("WebSocket not connected")
        
        try:
            message = json.dumps(data)
            await self.websocket.send(message)
            self.logger.debug(f"Sent WebSocket message: {message}")
        except Exception as e:
            self.logger.error(f"Failed to send WebSocket message: {e}")
            raise
