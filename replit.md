# PTFS ATC24 Discord Bot

## Overview

This is a Discord bot designed for PTFS (Pilot Training Flight Simulator) ATC24 that streams real-time flightplan data and manages airline operations. The bot connects to a WebSocket server to receive flight data and presents it in organized Discord embeds. It features flight tracking capabilities, airline statistics, administrative commands, and integration with PTFS game servers.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Bot Framework
- Built using discord.py library with command extension framework
- Uses Discord intents for message content, guilds, and member access
- Implements cog-based architecture for modular command organization
- Features automatic cog loading during startup

### WebSocket Integration
- Custom WebSocket client for real-time flight data streaming
- Implements automatic reconnection with configurable delay intervals
- Handles connection management with ping/pong heartbeat system
- Processes incoming flightplan data and triggers Discord notifications

### Command Structure
- Prefix-based command system with case-insensitive matching
- Three main command categories:
  - Flight operations (`flight` group)
  - Administrative functions (`admin` group) 
  - Airline statistics (integrated into other commands)
- Role-based access control for administrative commands

### Data Management
- In-memory storage for active flights and flight history
- Statistics tracking for airlines and pilots including:
  - Flight counts and distances
  - Route frequency analysis
  - Aircraft usage patterns
- Rate limiting for message updates to prevent spam

### Configuration System
- Environment variable-based configuration
- Feature flags for enabling/disabling functionality
- Configurable colors, timeouts, and rate limits
- Support for multiple PTFS server instances

### Error Handling and Logging
- Comprehensive logging system with file and console output
- Structured error handling with context preservation
- Automatic log rotation and level-based filtering
- Command usage tracking and audit trails

## External Dependencies

### Discord API
- discord.py library for Discord bot functionality
- Requires Discord bot token and channel permissions
- Uses embed messaging for rich content display

### WebSocket Server
- Connects to external PTFS ATC24 WebSocket endpoint
- Receives real-time flightplan and aircraft position data
- Requires websocket server URL configuration

### PTFS Game Integration
- Integrates with PTFS server APIs for airline data
- Requires PTFS server ID and API key configuration
- Supports multiple server instances

### System Dependencies
- Python 3.8+ runtime environment
- psutil library for system monitoring
- python-dotenv for environment variable management
- asyncio for asynchronous operations

### Optional Services
- File-based logging system (configurable path)
- Support for external airline API endpoints
- Extensible for database integration (currently memory-based)