"""
Logging configuration for PTFS ATC24 Discord Bot.
"""

import logging
import logging.handlers
import os
import sys
from datetime import datetime

def setup_logging(log_level: str = "INFO", log_file: str = "ptfs_bot.log"):
    """Setup logging configuration for the bot.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Path to log file
    """
    
    # Create logs directory if it doesn't exist
    log_dir = os.path.dirname(log_file) if os.path.dirname(log_file) else "logs"
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    # Set logging level
    level = getattr(logging, log_level.upper(), logging.INFO)
    
    # Create formatters
    detailed_formatter = logging.Formatter(
        fmt='%(asctime)s | %(levelname)-8s | %(name)-20s | %(funcName)-15s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    simple_formatter = logging.Formatter(
        fmt='%(asctime)s | %(levelname)-8s | %(message)s',
        datefmt='%H:%M:%S'
    )
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    
    # Remove existing handlers
    root_logger.handlers.clear()
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(simple_formatter)
    root_logger.addHandler(console_handler)
    
    # File handler with rotation
    if log_file:
        file_handler = logging.handlers.RotatingFileHandler(
            filename=log_file,
            maxBytes=10 * 1024 * 1024,  # 10 MB
            backupCount=5,
            encoding='utf-8'
        )
        file_handler.setLevel(level)
        file_handler.setFormatter(detailed_formatter)
        root_logger.addHandler(file_handler)
    
    # Set specific logger levels to reduce noise
    logging.getLogger('discord').setLevel(logging.WARNING)
    logging.getLogger('discord.http').setLevel(logging.WARNING)
    logging.getLogger('websockets').setLevel(logging.WARNING)
    logging.getLogger('asyncio').setLevel(logging.WARNING)
    
    # Log startup message
    logger = logging.getLogger(__name__)
    logger.info("=" * 50)
    logger.info("PTFS ATC24 Discord Bot - Logging System Initialized")
    logger.info(f"Log Level: {log_level.upper()}")
    logger.info(f"Log File: {log_file}")
    logger.info(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 50)

class ContextFilter(logging.Filter):
    """Custom logging filter to add context information."""
    
    def filter(self, record):
        """Add custom context to log records."""
        # Add bot context if available
        if hasattr(record, 'guild_id'):
            record.msg = f"[Guild:{record.guild_id}] {record.msg}"
        
        if hasattr(record, 'user_id'):
            record.msg = f"[User:{record.user_id}] {record.msg}"
        
        return True

def get_logger(name: str) -> logging.Logger:
    """Get a logger with the specified name.
    
    Args:
        name: Logger name
    
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    
    # Add context filter
    context_filter = ContextFilter()
    logger.addFilter(context_filter)
    
    return logger

def log_command_usage(ctx, command_name: str):
    """Log command usage with context.
    
    Args:
        ctx: Discord command context
        command_name: Name of the command being executed
    """
    logger = logging.getLogger(__name__)
    
    guild_name = ctx.guild.name if ctx.guild else "DM"
    user = f"{ctx.author.name}#{ctx.author.discriminator}"
    
    extra = {
        'guild_id': ctx.guild.id if ctx.guild else None,
        'user_id': ctx.author.id
    }
    
    logger.info(
        f"Command '{command_name}' executed by {user} in {guild_name}",
        extra=extra
    )

def log_error_with_context(logger, error: Exception, context: str = ""):
    """Log an error with additional context.
    
    Args:
        logger: Logger instance
        error: Exception that occurred
        context: Additional context information
    """
    error_msg = f"{type(error).__name__}: {str(error)}"
    
    if context:
        error_msg = f"{context} - {error_msg}"
    
    logger.error(error_msg, exc_info=True)
