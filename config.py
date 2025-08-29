"""
Configuration management for PTFS ATC24 Discord Bot.
"""

import os
from typing import Optional

class Config:
    """Configuration class for bot settings."""
    
    def __init__(self):
        """Initialize configuration from environment variables."""
        
        # Load persistent settings first
        self._load_persistent_settings()
        
        # Discord Configuration
        self.DISCORD_TOKEN: str = os.getenv('DISCORD_TOKEN', '')
        self.COMMAND_PREFIX: str = os.getenv('COMMAND_PREFIX', '!')
        self.FLIGHTPLAN_CHANNEL_ID: Optional[int] = self._get_int_env('FLIGHTPLAN_CHANNEL_ID') or self._persistent_settings.get('FLIGHTPLAN_CHANNEL_ID')
        self.ROSTER_CHANNEL_ID: Optional[int] = self._get_int_env('ROSTER_CHANNEL_ID') or self._persistent_settings.get('ROSTER_CHANNEL_ID')
        
        # WebSocket Configuration
        self.WEBSOCKET_URL: str = os.getenv('WEBSOCKET_URL', '')
        self.WEBSOCKET_RECONNECT_DELAY: int = int(os.getenv('WEBSOCKET_RECONNECT_DELAY', '5'))
        self.WEBSOCKET_TIMEOUT: int = int(os.getenv('WEBSOCKET_TIMEOUT', '30'))
        
        # Bot Configuration
        self.MAX_MESSAGE_LENGTH: int = int(os.getenv('MAX_MESSAGE_LENGTH', '2000'))
        self.EMBED_COLOR: int = int(os.getenv('EMBED_COLOR', '0x00ff00'), 16)  # Green
        self.ERROR_COLOR: int = int(os.getenv('ERROR_COLOR', '0xff0000'), 16)  # Red
        self.WARNING_COLOR: int = int(os.getenv('WARNING_COLOR', '0xffaa00'), 16)  # Orange
        
        # Logging Configuration
        self.LOG_LEVEL: str = os.getenv('LOG_LEVEL', 'INFO')
        self.LOG_FILE: str = os.getenv('LOG_FILE', 'ptfs_bot.log')
        
        # PTFS ATC24 Specific Configuration
        self.AIRLINE_API_KEY: str = os.getenv('AIRLINE_API_KEY', '')
        self.PTFS_SERVER_ID: str = os.getenv('PTFS_SERVER_ID', '')
        
        # Rate Limiting
        self.COMMAND_COOLDOWN: int = int(os.getenv('COMMAND_COOLDOWN', '3'))
        self.MAX_FLIGHTPLAN_UPDATES_PER_MINUTE: int = int(os.getenv('MAX_FLIGHTPLAN_UPDATES_PER_MINUTE', '10'))
        
        # Feature Flags
        self.ENABLE_AIRLINE_STATS: bool = os.getenv('ENABLE_AIRLINE_STATS', 'true').lower() == 'true'
        self.ENABLE_FLIGHT_TRACKING: bool = os.getenv('ENABLE_FLIGHT_TRACKING', 'true').lower() == 'true'
        self.ENABLE_AIRPORT_STATUS: bool = os.getenv('ENABLE_AIRPORT_STATUS', 'true').lower() == 'true'
        
    def _get_int_env(self, key: str) -> Optional[int]:
        """Get integer from environment variable, return None if not set or invalid."""
        value = os.getenv(key)
        if value:
            try:
                return int(value)
            except ValueError:
                return None
        return None
    
    def validate(self) -> list[str]:
        """Validate configuration and return list of errors."""
        errors = []
        
        if not self.DISCORD_TOKEN:
            errors.append("DISCORD_TOKEN is required")
        
        if not self.WEBSOCKET_URL:
            errors.append("WEBSOCKET_URL is required")
        
        if self.WEBSOCKET_RECONNECT_DELAY < 1:
            errors.append("WEBSOCKET_RECONNECT_DELAY must be at least 1 second")
        
        if self.MAX_MESSAGE_LENGTH > 2000:
            errors.append("MAX_MESSAGE_LENGTH cannot exceed Discord's 2000 character limit")
        
        return errors
    
    def _load_persistent_settings(self):
        """Load persistent settings from JSON file."""
        import json
        try:
            with open('bot_settings.json', 'r') as f:
                self._persistent_settings = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            self._persistent_settings = {}
