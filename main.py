#!/usr/bin/env python3
"""
PTFS ATC24 Discord Bot
Main entry point for the Discord bot that streams flightplan data and manages airline operations.
"""

import asyncio
import logging
import os
from dotenv import load_dotenv

from bot import PTFSBot
from config import Config
from utils.logger import setup_logging

# Load environment variables
load_dotenv()

async def main():
    """Main entry point for the bot."""
    # Setup logging
    setup_logging()
    logger = logging.getLogger(__name__)
    
    # Load configuration
    config = Config()
    
    # Validate required environment variables
    if not config.DISCORD_TOKEN:
        logger.error("DISCORD_TOKEN environment variable is required")
        return
    
    if not config.WEBSOCKET_URL:
        logger.error("WEBSOCKET_URL environment variable is required")
        return
    
    # Create and run the bot
    bot = PTFSBot(config)
    
    try:
        logger.info("Starting PTFS ATC24 Discord Bot...")
        await bot.start(config.DISCORD_TOKEN)
    except KeyboardInterrupt:
        logger.info("Bot shutdown requested by user")
    except Exception as e:
        logger.error(f"Fatal error occurred: {e}")
    finally:
        if not bot.is_closed():
            await bot.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nBot shutdown requested by user")
    except Exception as e:
        print(f"Failed to start bot: {e}")
