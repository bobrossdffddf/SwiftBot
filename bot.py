"""
PTFS ATC24 Discord Bot
Main bot class with cog management and websocket integration.
"""

import asyncio
import logging
import discord
from discord.ext import commands, tasks

from websocket_client import WebSocketClient
from utils.formatters import format_flightplan_embed

class PTFSBot(commands.Bot):
    """Main Discord bot class for PTFS ATC24."""
    
    def __init__(self, config):
        """Initialize the bot with configuration."""
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        intents.members = True
        
        super().__init__(
            command_prefix=config.COMMAND_PREFIX,
            intents=intents,
            help_command=None,
            case_insensitive=True
        )
        
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.websocket_client = None
        self.flightplan_channels = {}  # Store per-guild channels
        self.is_ready = False
        
    async def setup_hook(self):
        """Setup hook called when bot is starting up."""
        self.logger.info("Setting up bot...")
        
        # Load cogs
        initial_cogs = [
            'cogs.flightplan',
            'cogs.admin',
            'cogs.airline_stats',
            'cogs.info',
            'cogs.roster',
            'cogs.flight_logs',
            'cogs.flight_dashboard',
            'cogs.suggestions'
        ]
        
        for cog in initial_cogs:
            try:
                await self.load_extension(cog)
                self.logger.info(f"Loaded cog: {cog}")
            except Exception as e:
                self.logger.error(f"Failed to load cog {cog}: {e}")
        
        # Sync slash commands
        try:
            synced = await self.tree.sync()
            self.logger.info(f"Synced {len(synced)} slash commands")
        except Exception as e:
            self.logger.error(f"Failed to sync slash commands: {e}")
        
        # Start background tasks
        self.websocket_monitor.start()
        
    async def on_ready(self):
        """Called when the bot is ready and connected to Discord."""
        self.logger.info(f"Bot logged in as {self.user} (ID: {self.user.id})")
        self.logger.info(f"Connected to {len(self.guilds)} guilds")
        
        # Set bot status
        activity = discord.Activity(
            type=discord.ActivityType.watching,
            name=f"PTFS ATC24 flights | /help"
        )
        await self.change_presence(activity=activity, status=discord.Status.online)
        
        # Get flightplan channels for all guilds
        await self.load_guild_channels()
        
        # Initialize websocket client
        if self.config.WEBSOCKET_URL:
            self.websocket_client = WebSocketClient(
                self.config.WEBSOCKET_URL,
                self.on_flightplan_data,
                self.config.WEBSOCKET_RECONNECT_DELAY
            )
            await self.websocket_client.connect()
        
        self.is_ready = True
        self.logger.info("Bot is fully ready and operational")
    
    async def load_guild_channels(self):
        """Load flightplan channels for all guilds."""
        try:
            import json
            import os
            
            # Load settings from bot_settings.json
            settings_file = 'bot_settings.json'
            if os.path.exists(settings_file):
                with open(settings_file, 'r') as f:
                    settings = json.load(f)
                
                # Check for guild-specific channels
                for guild in self.guilds:
                    guild_key = f'FLIGHTPLAN_CHANNEL_ID_{guild.id}'
                    if guild_key in settings:
                        channel_id = settings[guild_key]
                        channel = self.get_channel(channel_id)
                        if channel:
                            self.flightplan_channels[guild.id] = channel
                            self.logger.info(f"Flightplan channel set for {guild.name}: #{channel.name}")
                
                # Fallback to global setting
                if 'FLIGHTPLAN_CHANNEL_ID' in settings and not self.flightplan_channels:
                    channel_id = settings['FLIGHTPLAN_CHANNEL_ID']
                    channel = self.get_channel(channel_id)
                    if channel:
                        self.flightplan_channels[channel.guild.id] = channel
                        self.logger.info(f"Global flightplan channel set: #{channel.name}")
            
        except Exception as e:
            self.logger.error(f"Error loading guild channels: {e}")
        
    async def on_message(self, message):
        """Handle incoming messages."""
        if message.author == self.user:
            return
            
        # Process commands
        await self.process_commands(message)
    
    async def on_command_error(self, ctx, error):
        """Handle command errors."""
        if isinstance(error, commands.CommandNotFound):
            return
        elif isinstance(error, commands.MissingPermissions):
            await ctx.send("❌ You don't have permission to use this command.")
        elif isinstance(error, commands.BotMissingPermissions):
            await ctx.send("❌ I don't have the required permissions to execute this command.")
        elif isinstance(error, commands.CommandOnCooldown):
            await ctx.send(f"⏰ Command is on cooldown. Try again in {error.retry_after:.2f} seconds.")
        else:
            self.logger.error(f"Command error in {ctx.command}: {error}")
            await ctx.send("❌ An error occurred while executing the command.")
    
    async def on_app_command_error(self, interaction: discord.Interaction, error: discord.app_commands.AppCommandError):
        """Handle app command (slash command) errors."""
        if isinstance(error, discord.app_commands.CommandOnCooldown):
            if not interaction.response.is_done():
                await interaction.response.send_message(
                    f"⏰ Command is on cooldown. Try again in {error.retry_after:.2f} seconds.",
                    ephemeral=True
                )
            else:
                await interaction.followup.send(
                    f"⏰ Command is on cooldown. Try again in {error.retry_after:.2f} seconds."
                )
        elif isinstance(error, discord.app_commands.MissingPermissions):
            if not interaction.response.is_done():
                await interaction.response.send_message(
                    "❌ You don't have permission to use this command.",
                    ephemeral=True
                )
            else:
                await interaction.followup.send("❌ You don't have permission to use this command.")
        elif isinstance(error, discord.errors.NotFound) and "Unknown interaction" in str(error):
            # Handle interaction timeout gracefully
            self.logger.warning(f"Interaction timeout for command: {interaction.command.name if interaction.command else 'unknown'}")
        else:
            # Log the error and try to respond
            self.logger.error(f"App command error in {interaction.command.name if interaction.command else 'unknown'}: {error}")
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message(
                        "❌ An error occurred while executing the command.",
                        ephemeral=True
                    )
                else:
                    await interaction.followup.send("❌ An error occurred while executing the command.")
            except Exception as e:
                self.logger.error(f"Failed to send error response: {e}")
    
    async def on_flightplan_data(self, data):
        """Handle incoming flightplan data from websocket."""
        self.logger.debug(f"Processing flight data: {data}")
        
        if not self.flightplan_channels or not self.is_ready:
            self.logger.warning(f"Cannot process flight data - channels: {len(self.flightplan_channels)}, ready: {self.is_ready}")
            return
        
        try:
            # Handle Flight Plan data (real flight plans with routes and real callsigns)
            if isinstance(data, dict) and data.get('t') in ['FLIGHT_PLAN', 'EVENT_FLIGHT_PLAN'] and 'd' in data:
                flight_plan = data['d']
                self.logger.info(f"DEBUG: Received flight plan - Type: {data.get('t')} - Raw data: {flight_plan}")
                
                # Get callsigns for filtering and display
                filed_callsign = flight_plan.get('callsign', 'Unknown')  # What user filed (e.g., SWQ-6767)
                real_callsign = flight_plan.get('realcallsign', '')      # Real airline callsign (e.g., Air Canadian-9363)
                
                # Filter by approved airline callsigns using the FILED callsign
                approved_callsigns = ['ASCL', 'SWQ', 'SFF', 'WFC', 'ITI', 'SWT']
                filed_callsign_upper = filed_callsign.upper()
                
                self.logger.info(f"DEBUG: Checking callsign '{filed_callsign}' against approved prefixes")
                
                # Check if FILED callsign starts with any of the approved prefixes
                if any(filed_callsign_upper.startswith(prefix) for prefix in approved_callsigns):
                    # Always use the filed callsign for display (e.g., SWQ-6767)
                    display_callsign = filed_callsign
                    self.logger.info(f"Found approved flight plan - Filed: {filed_callsign}, Display: {display_callsign} - Pilot: {flight_plan.get('robloxName')}")
                    
                    flight_data = {
                        'callsign': display_callsign,
                        'pilot': flight_plan.get('robloxName', 'Unknown'),
                        'aircraft': flight_plan.get('aircraft', 'Unknown'),
                        'flightrules': flight_plan.get('flightrules', 'Unknown'),
                        'departing': flight_plan.get('departing', 'Unknown'),
                        'arriving': flight_plan.get('arriving', 'Unknown'),
                        'route': flight_plan.get('route', 'N/A'),
                        'flightlevel': flight_plan.get('flightlevel', 'Unknown'),
                        'type': 'flightplan'
                    }
                    
                    # Parse and format the flight plan data
                    embed = format_flightplan_embed(flight_data)
                    
                    if embed:
                        # Send to all configured flightplan channels
                        posted_count = 0
                        for guild_id, channel in self.flightplan_channels.items():
                            try:
                                await channel.send(embed=embed)
                                posted_count += 1
                            except Exception as e:
                                self.logger.error(f"Failed to post to {channel.guild.name}: {e}")
                        
                        if posted_count > 0:
                            self.logger.info(f"Posted flight plan: {flight_data['callsign']} to {posted_count} servers")
                        
                        # Update flightplan cog with flight data
                        flightplan_cog = self.get_cog('FlightplanCog')
                        if flightplan_cog:
                            flightplan_cog.update_flight_data(flight_data)
                else:
                    self.logger.debug(f"Skipping flight plan - filed callsign not approved: {filed_callsign}")
                    
            # Also handle aircraft position data (for live tracking)
            elif isinstance(data, dict) and data.get('t') in ['ACFT_DATA', 'EVENT_ACFT_DATA'] and 'd' in data:
                flight_data_dict = data['d']
                
                # DEBUG: Log aircraft data but don't post (too spammy)
                self.logger.debug(f"DEBUG: Received aircraft position data for {len(flight_data_dict)} aircraft")
                
            else:
                # Handle other data formats if they exist
                self.logger.debug(f"Received data type: {data.get('t', 'unknown type')}")
                
        except Exception as e:
            self.logger.error(f"Error processing flight data: {e}")
    
    @tasks.loop(seconds=30)
    async def websocket_monitor(self):
        """Monitor websocket connection and reconnect if needed."""
        if self.websocket_client and not self.websocket_client.connected:
            self.logger.warning("WebSocket connection lost, attempting to reconnect...")
            try:
                await self.websocket_client.reconnect()
            except Exception as e:
                self.logger.error(f"Failed to reconnect websocket: {e}")
    
    @websocket_monitor.before_loop
    async def before_websocket_monitor(self):
        """Wait for bot to be ready before starting websocket monitor."""
        await self.wait_until_ready()
    
    async def close(self):
        """Clean shutdown of the bot."""
        self.logger.info("Shutting down bot...")
        
        # Stop background tasks
        if self.websocket_monitor.is_running():
            self.websocket_monitor.cancel()
        
        # Close websocket connection
        if self.websocket_client:
            await self.websocket_client.disconnect()
        
        # Close bot connection
        await super().close()
