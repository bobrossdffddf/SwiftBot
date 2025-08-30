"""
Admin commands cog for PTFS ATC24 Discord Bot.
"""

import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import sys
import psutil
import os
from datetime import datetime, timedelta

from utils.logger import log_command_usage, log_error_with_context

class AdminCog(commands.Cog):
    """Administrative commands for bot management."""
    
    def __init__(self, bot):
        """Initialize the admin cog."""
        self.bot = bot
        self.logger = self.bot.logger
        self.config = bot.config
        self.start_time = datetime.utcnow()
    
    def cog_check(self, ctx):
        """Check if user has admin permissions."""
        return ctx.author.guild_permissions.administrator or ctx.author.id == self.bot.owner_id
    
    @commands.group(name='admin', hidden=True)
    async def admin_group(self, ctx):
        """Administrative commands."""
        if ctx.invoked_subcommand is None:
            embed = discord.Embed(
                title="🔧 Admin Commands",
                description="Available administrative commands",
                color=self.config.EMBED_COLOR
            )
            
            embed.add_field(
                name=f"`{self.config.COMMAND_PREFIX}admin status`",
                value="Show bot status and statistics",
                inline=False
            )
            
            embed.add_field(
                name=f"`{self.config.COMMAND_PREFIX}admin reload <cog>`",
                value="Reload a specific cog",
                inline=False
            )
            
            embed.add_field(
                name=f"`{self.config.COMMAND_PREFIX}admin websocket`",
                value="Show websocket connection status",
                inline=False
            )
            
            embed.add_field(
                name=f"`{self.config.COMMAND_PREFIX}admin shutdown`",
                value="Safely shutdown the bot",
                inline=False
            )
            
            embed.add_field(
                name=f"`{self.config.COMMAND_PREFIX}admin set-flightplan-channel <channel>`",
                value="Set the channel for flight plan updates",
                inline=False
            )
            
            await ctx.send(embed=embed)
    
    @admin_group.command(name='status', aliases=['stats'])
    async def status_command(self, ctx):
        """Show bot status and statistics."""
        log_command_usage(ctx, 'admin status')
        
        # Calculate uptime
        uptime = datetime.utcnow() - self.start_time
        uptime_str = str(uptime).split('.')[0]  # Remove microseconds
        
        # Get system stats
        process = psutil.Process()
        memory_mb = process.memory_info().rss / 1024 / 1024
        cpu_percent = process.cpu_percent()
        
        # Get bot stats
        guilds = len(self.bot.guilds)
        users = len(self.bot.users)
        channels = len([ch for guild in self.bot.guilds for ch in guild.channels])
        
        # Get websocket status
        ws_status = "🟢 Connected" if self.bot.websocket_client and self.bot.websocket_client.connected else "🔴 Disconnected"
        
        embed = discord.Embed(
            title="📊 Bot Status",
            color=self.config.EMBED_COLOR,
            timestamp=datetime.utcnow()
        )
        
        embed.add_field(
            name="🤖 Bot Info",
            value=f"Uptime: {uptime_str}\nPing: {round(self.bot.latency * 1000)}ms\nGuilds: {guilds}\nUsers: {users}\nChannels: {channels}",
            inline=True
        )
        
        embed.add_field(
            name="💻 System Info",
            value=f"CPU: {cpu_percent:.1f}%\nMemory: {memory_mb:.1f} MB\nPython: {sys.version.split()[0]}",
            inline=True
        )
        
        embed.add_field(
            name="🔗 Connections",
            value=f"WebSocket: {ws_status}\nDiscord: 🟢 Connected",
            inline=True
        )
        
        # Add flight statistics if available
        flightplan_cog = self.bot.get_cog('FlightplanCog')
        if flightplan_cog:
            active_flights = len(flightplan_cog.active_flights)
            total_history = len(flightplan_cog.flight_history)
            
            embed.add_field(
                name="✈️ Flight Data",
                value=f"Active: {active_flights}\nHistory: {total_history}",
                inline=True
            )
        
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)
        embed.set_footer(text="PTFS ATC24 Bot Status")
        
        await ctx.send(embed=embed)
    
    @admin_group.command(name='reload')
    async def reload_cog(self, ctx, cog_name: str):
        """Reload a specific cog."""
        log_command_usage(ctx, f'admin reload {cog_name}')
        
        try:
            # Add cogs. prefix if not present
            if not cog_name.startswith('cogs.'):
                cog_name = f'cogs.{cog_name}'
            
            # Reload the cog
            await self.bot.reload_extension(cog_name)
            
            embed = discord.Embed(
                title="✅ Cog Reloaded",
                description=f"Successfully reloaded `{cog_name}`",
                color=self.config.EMBED_COLOR
            )
            
            await ctx.send(embed=embed)
            self.logger.info(f"Cog reloaded: {cog_name}")
            
        except Exception as e:
            embed = discord.Embed(
                title="❌ Reload Failed",
                description=f"Failed to reload `{cog_name}`:\n```{str(e)}```",
                color=self.config.ERROR_COLOR
            )
            
            await ctx.send(embed=embed)
            log_error_with_context(self.logger, e, f"Failed to reload cog: {cog_name}")
    
    @admin_group.command(name='websocket', aliases=['ws'])
    async def websocket_status(self, ctx):
        """Show detailed websocket connection status."""
        log_command_usage(ctx, 'admin websocket')
        
        embed = discord.Embed(
            title="🔗 WebSocket Status",
            color=self.config.EMBED_COLOR,
            timestamp=datetime.utcnow()
        )
        
        if self.bot.websocket_client:
            ws_client = self.bot.websocket_client
            
            status = "🟢 Connected" if ws_client.connected else "🔴 Disconnected"
            embed.add_field(
                name="Connection Status",
                value=status,
                inline=True
            )
            
            embed.add_field(
                name="WebSocket URL",
                value=f"`{ws_client.url}`",
                inline=True
            )
            
            embed.add_field(
                name="Reconnect Delay",
                value=f"{ws_client.reconnect_delay}s",
                inline=True
            )
            
            embed.add_field(
                name="Auto Reconnect",
                value="🟢 Enabled" if ws_client.should_reconnect else "🔴 Disabled",
                inline=True
            )
            
            embed.add_field(
                name="Reconnecting",
                value="🟡 Yes" if ws_client.reconnecting else "🟢 No",
                inline=True
            )
        else:
            embed.add_field(
                name="Status",
                value="❌ WebSocket client not initialized",
                inline=False
            )
        
        await ctx.send(embed=embed)
    
    @admin_group.command(name='reconnect')
    async def reconnect_websocket(self, ctx):
        """Manually reconnect the websocket."""
        log_command_usage(ctx, 'admin reconnect')
        
        if not self.bot.websocket_client:
            embed = discord.Embed(
                title="❌ Error",
                description="WebSocket client not initialized",
                color=self.config.ERROR_COLOR
            )
            await ctx.send(embed=embed)
            return
        
        embed = discord.Embed(
            title="🔄 Reconnecting...",
            description="Attempting to reconnect WebSocket connection...",
            color=self.config.WARNING_COLOR
        )
        message = await ctx.send(embed=embed)
        
        try:
            await self.bot.websocket_client.reconnect()
            
            embed = discord.Embed(
                title="✅ Reconnected",
                description="WebSocket connection restored successfully",
                color=self.config.EMBED_COLOR
            )
            await message.edit(embed=embed)
            
        except Exception as e:
            embed = discord.Embed(
                title="❌ Reconnection Failed",
                description=f"Failed to reconnect: {str(e)}",
                color=self.config.ERROR_COLOR
            )
            await message.edit(embed=embed)
            log_error_with_context(self.logger, e, "Manual websocket reconnection failed")
    
    @admin_group.command(name='shutdown', aliases=['stop'])
    async def shutdown_bot(self, ctx):
        """Safely shutdown the bot."""
        log_command_usage(ctx, 'admin shutdown')
        
        embed = discord.Embed(
            title="⚠️ Shutdown Confirmation",
            description="Are you sure you want to shutdown the bot?",
            color=self.config.WARNING_COLOR
        )
        
        message = await ctx.send(embed=embed)
        await message.add_reaction("✅")
        await message.add_reaction("❌")
        
        def check(reaction, user):
            return (user == ctx.author and 
                   str(reaction.emoji) in ["✅", "❌"] and 
                   reaction.message.id == message.id)
        
        try:
            reaction, user = await self.bot.wait_for('reaction_add', timeout=30.0, check=check)
            
            if str(reaction.emoji) == "✅":
                embed = discord.Embed(
                    title="🔴 Shutting Down",
                    description="Bot is shutting down...",
                    color=self.config.ERROR_COLOR
                )
                await message.edit(embed=embed)
                
                self.logger.info(f"Bot shutdown initiated by {ctx.author}")
                await self.bot.close()
            else:
                embed = discord.Embed(
                    title="✅ Cancelled",
                    description="Shutdown cancelled",
                    color=self.config.EMBED_COLOR
                )
                await message.edit(embed=embed)
                
        except asyncio.TimeoutError:
            embed = discord.Embed(
                title="⏰ Timeout",
                description="Shutdown confirmation timed out",
                color=self.config.WARNING_COLOR
            )
            await message.edit(embed=embed)
    
    @admin_group.command(name='logs')
    async def show_logs(self, ctx, lines: int = 50):
        """Show recent log entries."""
        log_command_usage(ctx, f'admin logs {lines}')
        
        lines = max(1, min(lines, 100))  # Limit between 1-100
        
        try:
            log_file = self.config.LOG_FILE
            if os.path.exists(log_file):
                with open(log_file, 'r', encoding='utf-8') as f:
                    log_lines = f.readlines()
                
                recent_logs = log_lines[-lines:]
                log_content = ''.join(recent_logs)
                
                # Split into chunks if too long
                if len(log_content) > 1900:
                    log_content = log_content[-1900:]
                    log_content = "...\n" + log_content[log_content.find('\n', 1):]
                
                embed = discord.Embed(
                    title=f"📝 Recent Logs ({len(recent_logs)} lines)",
                    description=f"```\n{log_content}\n```",
                    color=self.config.EMBED_COLOR
                )
            else:
                embed = discord.Embed(
                    title="❌ Log File Not Found",
                    description=f"Log file `{log_file}` does not exist",
                    color=self.config.ERROR_COLOR
                )
            
            await ctx.send(embed=embed)
            
        except Exception as e:
            embed = discord.Embed(
                title="❌ Error Reading Logs",
                description=f"Failed to read log file: {str(e)}",
                color=self.config.ERROR_COLOR
            )
            await ctx.send(embed=embed)
    
    @app_commands.command(name='set-channel', description='Set channels for bot functions (Admin only)')
    @app_commands.describe(
        channel_type='Type of channel to set',
        channel='The channel to set for this function'
    )
    @app_commands.choices(channel_type=[
        app_commands.Choice(name='Flight Plans', value='flightplan'),
        app_commands.Choice(name='Roster', value='roster')
    ])
    async def set_channel_slash(self, interaction: discord.Interaction, channel_type: str, channel: discord.TextChannel):
        """Set channels for different bot functions."""
        try:
            # Check if user is admin
            if not interaction.user.guild_permissions.administrator:
                await interaction.response.send_message(
                    "❌ You don't have permission to use this command.",
                    ephemeral=True
                )
                return
            
            if channel_type == 'flightplan':
                # Update the bot's flightplan channel for this guild
                self.bot.flightplan_channels[interaction.guild.id] = channel
                self.save_channel_setting(f'FLIGHTPLAN_CHANNEL_ID_{interaction.guild.id}', channel.id)
                
                embed = discord.Embed(
                    title="✅ Flight Plan Channel Set",
                    description=f"Flight plan updates will now be posted in {channel.mention}",
                    color=self.config.EMBED_COLOR
                )
                
                self.logger.info(f"Flight plan channel set to #{channel.name} ({channel.id}) by {interaction.user}")
                
            elif channel_type == 'roster':
                # Update roster channel
                self.save_channel_setting('ROSTER_CHANNEL_ID', channel.id)
                
                embed = discord.Embed(
                    title="✅ Roster Channel Set",
                    description=f"Roster updates will now be posted in {channel.mention}",
                    color=self.config.EMBED_COLOR
                )
                
                self.logger.info(f"Roster channel set to #{channel.name} ({channel.id}) by {interaction.user}")
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            self.logger.error(f"Error in set-channel command: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message(
                    f"❌ Failed to set channel: {str(e)}",
                    ephemeral=True
                )
    
    @admin_group.command(name='set-flightplan-channel')
    async def set_flightplan_channel_prefix(self, ctx, channel: discord.TextChannel):
        """Set the flight plan channel where flight updates will be posted (prefix version)."""
        log_command_usage(ctx, f'admin set-flightplan-channel {channel.id}')
        
        try:
            # Update the bot's flightplan channel for this guild
            self.bot.flightplan_channels[ctx.guild.id] = channel
            
            # Save to persistent config
            self.save_channel_setting(f'FLIGHTPLAN_CHANNEL_ID_{ctx.guild.id}', channel.id)
            
            embed = discord.Embed(
                title="✅ Flight Plan Channel Set",
                description=f"Flight plan updates will now be posted in {channel.mention}\n\n"
                           f"Setting has been saved permanently.",
                color=self.config.EMBED_COLOR
            )
            
            # Send DM to user for privacy
            await ctx.author.send(embed=embed)
            
            self.logger.info(f"Flight plan channel set to #{channel.name} ({channel.id}) by {ctx.author}")
            
        except Exception as e:
            try:
                await ctx.author.send(f"❌ Failed to set flight plan channel: {str(e)}")
            except:
                pass
            log_error_with_context(self.logger, e, "Failed to set flight plan channel")
    
    def save_channel_setting(self, key: str, value: int):
        """Save channel setting to persistent storage."""
        try:
            import os
            import json
            
            # Create settings file if it doesn't exist
            settings_file = 'bot_settings.json'
            settings = {}
            
            if os.path.exists(settings_file):
                with open(settings_file, 'r') as f:
                    settings = json.load(f)
            
            settings[key] = value
            
            with open(settings_file, 'w') as f:
                json.dump(settings, f, indent=2)
            
            # Also update the config object
            setattr(self.config, key, value)
            
            self.logger.info(f"Saved {key} = {value} to persistent storage")
            
        except Exception as e:
            self.logger.error(f"Failed to save setting {key}: {e}")

async def setup(bot):
    """Setup function for the cog."""
    await bot.add_cog(AdminCog(bot))
