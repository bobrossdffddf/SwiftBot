"""
Online roster cog for PTFS ATC24 Discord Bot.
Tracks who is online/offline with timestamps.
"""

import discord
from discord.ext import commands
from discord import app_commands
from datetime import datetime, timezone
from typing import Dict, Optional
import json
import os

from utils.logger import log_command_usage

class RosterCog(commands.Cog):
    """Online roster management for PTFS ATC24."""
    
    def __init__(self, bot):
        """Initialize the roster cog."""
        self.bot = bot
        self.logger = self.bot.logger
        self.config = bot.config
        
        # Storage for online users
        self.roster_file = "data/roster.json"
        self.online_users = self.load_roster()
        
        # Ensure data directory exists
        os.makedirs("data", exist_ok=True)
    
    def load_roster(self) -> Dict:
        """Load roster data from file."""
        if os.path.exists(self.roster_file):
            try:
                with open(self.roster_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                self.logger.error(f"Error loading roster: {e}")
        return {}
    
    def save_roster(self):
        """Save roster data to file."""
        try:
            with open(self.roster_file, 'w') as f:
                json.dump(self.online_users, f, indent=2)
        except Exception as e:
            self.logger.error(f"Error saving roster: {e}")
    
    def format_timestamp(self, dt: datetime) -> str:
        """Format timestamp as YYMMDDHHMMZ."""
        return dt.strftime("%y%m%d%H%MZ")
    
    def get_current_timestamp(self) -> str:
        """Get current timestamp in YYMMDDHHMMZ format."""
        return self.format_timestamp(datetime.now(timezone.utc))
    
    @app_commands.command(name='online', description='Log yourself online/offline')
    @app_commands.describe(action='Choose to log online or offline')
    @app_commands.choices(action=[
        app_commands.Choice(name='Online', value='online'),
        app_commands.Choice(name='Offline', value='offline')
    ])
    async def online_command(self, interaction: discord.Interaction, action: str = 'online'):
        """Log user online or offline."""
        try:
            # Respond immediately to prevent timeout
            user_id = str(interaction.user.id)
            user_mention = interaction.user.mention
            current_time = self.get_current_timestamp()
            
            if action.lower() == 'online':
                # Log user online
                self.online_users[user_id] = {
                    'user_mention': user_mention,
                    'username': interaction.user.display_name,
                    'online_time': current_time,
                    'offline_time': '---'
                }
                
                # Send immediate response
                await interaction.response.send_message(
                    f"✅ You've been logged online at {current_time}",
                    ephemeral=True
                )
                
            else:  # offline
                if user_id in self.online_users:
                    # Update offline time
                    self.online_users[user_id]['offline_time'] = current_time
                    
                    # Send immediate response
                    await interaction.response.send_message(
                        f"✅ You've been logged offline at {current_time}",
                        ephemeral=True
                    )
                else:
                    await interaction.response.send_message(
                        "❌ You're not currently logged as online.",
                        ephemeral=True
                    )
                    return
            
            # Save roster data (do this after responding to prevent timeout)
            self.save_roster()
            
            # Update or create roster embed in channel (also after responding)
            await self.update_roster_embed(interaction.guild)
            
        except Exception as e:
            self.logger.error(f"Error in online command: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message("❌ An error occurred while updating your status.", ephemeral=True)
    
    async def update_roster_embed(self, guild):
        """Update the roster embed in the designated channel."""
        # Try to find existing roster message or create new one
        roster_channel_id = getattr(self.config, 'ROSTER_CHANNEL_ID', None)
        
        if not roster_channel_id:
            # If no specific channel set, use the channel where command was used
            return
        
        channel = guild.get_channel(roster_channel_id)
        if not channel:
            return
        
        embed = self.create_roster_embed()
        
        # Look for existing roster message
        async for message in channel.history(limit=50):
            if (message.author == self.bot.user and 
                message.embeds and 
                message.embeds[0].title and 
                "Online Roster" in message.embeds[0].title):
                try:
                    await message.edit(embed=embed)
                    return
                except discord.NotFound:
                    pass
        
        # If no existing message found, send new one
        await channel.send(embed=embed)
    
    def create_roster_embed(self) -> discord.Embed:
        """Create the roster embed."""
        embed = discord.Embed(
            title="📋 PTFS ATC24 Online Roster",
            description="🔴 **LIVE ROSTER** • Real-time staff and pilot status\n\n"
                       "💡 **How to use:**\n"
                       "• Use `/online` to log yourself online\n"
                       "• Use `/online offline` when you go offline\n"
                       "• You can log offline later if needed\n\n"
                       "📝 **Format:** @Username ON[TIME] [OFFLINE_TIME]",
            color=0x00ff41,  # Bright green
            timestamp=datetime.utcnow()
        )
        
        # Separate online and offline users
        online_users = {}
        offline_users = {}
        
        for user_id, data in self.online_users.items():
            if data['offline_time'] == '---':
                online_users[user_id] = data
            else:
                offline_users[user_id] = data
        
        if not self.online_users:
            embed.add_field(
                name="Status",
                value="No one is currently logged online.",
                inline=False
            )
        else:
            # Sort users by online time
            if online_users:
                sorted_online = sorted(
                    online_users.items(),
                    key=lambda x: x[1]['online_time'],
                    reverse=True
                )
                
                online_text = ""
                for user_id, data in sorted_online:
                    user_mention = data['user_mention']
                    online_time = data['online_time']
                    online_text += f"{user_mention} ON{online_time} ---\n"
                
                # Limit text length to prevent embed issues
                if len(online_text) > 1020:
                    lines = online_text.strip().split('\n')
                    online_text = '\n'.join(lines[:10]) + f'\n*... and {len(lines)-10} more online*'
                
                embed.add_field(
                    name="🟢 Currently Online",
                    value=online_text,
                    inline=False
                )
            
            if offline_users:
                sorted_offline = sorted(
                    offline_users.items(),
                    key=lambda x: x[1]['offline_time'],
                    reverse=True
                )
                
                offline_text = ""
                for user_id, data in sorted_offline:
                    user_mention = data['user_mention']
                    online_time = data['online_time']
                    offline_time = data['offline_time']
                    offline_text += f"{user_mention} ON{online_time} {offline_time}\n"
                
                # Limit offline list to most recent 10
                if len(offline_text) > 1020:
                    lines = offline_text.strip().split('\n')
                    offline_text = '\n'.join(lines[:10]) + f'\n*... and {len(lines)-10} more offline*'
                
                embed.add_field(
                    name="🔴 Recently Offline",
                    value=offline_text,
                    inline=False
                )
        
        # Add statistics footer
        total_users = len(self.online_users)
        online_count = len([u for u in self.online_users.values() if u['offline_time'] == '---'])
        offline_count = total_users - online_count
        
        embed.set_footer(
            text=f"📊 {online_count} online • {offline_count} offline • Use /online to update status",
            icon_url=self.bot.user.display_avatar.url
        )
        return embed
    
    @app_commands.command(name='roster', description='Show the current online roster')
    async def show_roster(self, interaction: discord.Interaction):
        """Show the current roster."""
        try:
            # Defer the response to prevent timeout
            await interaction.response.defer(ephemeral=True)
            embed = self.create_roster_embed()
            await interaction.followup.send(embed=embed)
        except Exception as e:
            self.logger.error(f"Error in roster command: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message("❌ An error occurred while loading the roster.", ephemeral=True)
            else:
                await interaction.followup.send("❌ An error occurred while loading the roster.")
    
    @app_commands.command(name='clear-roster', description='Clear your roster entry (Admin only)')
    async def clear_roster_entry(self, interaction: discord.Interaction, user: discord.Member = None):
        """Clear a user's roster entry."""
        # Check if user is admin
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message(
                "❌ You don't have permission to use this command.",
                ephemeral=True
            )
            return
        
        target_user = user or interaction.user
        user_id = str(target_user.id)
        
        if user_id in self.online_users:
            del self.online_users[user_id]
            self.save_roster()
            
            await interaction.response.send_message(
                f"✅ Cleared roster entry for {target_user.mention}",
                ephemeral=True
            )
            
            # Update roster embed
            await self.update_roster_embed(interaction.guild)
        else:
            await interaction.response.send_message(
                f"❌ {target_user.mention} is not in the roster.",
                ephemeral=True
            )
    
    @app_commands.command(name='roster-channel', description='Set the roster channel (Admin only)')
    @app_commands.describe(channel='Channel where roster updates will be posted')
    async def set_roster_channel(self, interaction: discord.Interaction, channel: discord.TextChannel):
        """Set the roster channel."""
        # Check if user is admin
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message(
                "❌ You don't have permission to use this command.",
                ephemeral=True
            )
            return
        
        # For now, we'll just inform the user about the channel
        # In a full implementation, you'd want to save this to config
        await interaction.response.send_message(
            f"✅ Roster channel set to {channel.mention}\n"
            f"**Note:** Add `ROSTER_CHANNEL_ID={channel.id}` to your environment variables to make this permanent.",
            ephemeral=True
        )
        
        # Save channel setting to persistent storage
        admin_cog = self.bot.get_cog('AdminCog')
        if admin_cog:
            admin_cog.save_channel_setting('ROSTER_CHANNEL_ID', channel.id)
        
        # Post initial roster embed in the channel
        embed = self.create_roster_embed()
        await channel.send(embed=embed)
    
    @app_commands.command(name='force-offline', description='Force a user offline (Staff only)')
    @app_commands.describe(user='User to force offline')
    async def force_offline(self, interaction: discord.Interaction, user: discord.Member):
        """Force a user offline (Staff only)."""
        # Check if user has admin or staff permissions
        if not (interaction.user.guild_permissions.administrator or 
                any(role.name.lower() in ['staff', 'moderator', 'admin'] for role in interaction.user.roles)):
            await interaction.response.send_message(
                "❌ You don't have permission to use this command.",
                ephemeral=True
            )
            return
        
        user_id = str(user.id)
        current_time = self.get_current_timestamp()
        
        if user_id in self.online_users:
            # Force user offline
            self.online_users[user_id]['offline_time'] = current_time
            self.save_roster()
            
            embed = discord.Embed(
                title="✅ User Forced Offline",
                description=f"{user.mention} has been forced offline by {interaction.user.mention}",
                color=self.config.WARNING_COLOR
            )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
            # Update roster embed
            await self.update_roster_embed(interaction.guild)
            
            self.logger.info(f"User {user} forced offline by {interaction.user}")
        else:
            await interaction.response.send_message(
                f"❌ {user.mention} is not currently logged as online.",
                ephemeral=True
            )
    
    @app_commands.command(name='roster-stats', description='Show roster statistics (Staff only)')
    async def roster_stats(self, interaction: discord.Interaction):
        """Show detailed roster statistics."""
        # Check if user has admin or staff permissions
        if not (interaction.user.guild_permissions.administrator or 
                any(role.name.lower() in ['staff', 'moderator', 'admin'] for role in interaction.user.roles)):
            await interaction.response.send_message(
                "❌ You don't have permission to use this command.",
                ephemeral=True
            )
            return
        
        embed = discord.Embed(
            title="📊 Roster Statistics",
            color=self.config.EMBED_COLOR,
            timestamp=datetime.utcnow()
        )
        
        total_users = len(self.online_users)
        online_users = {k: v for k, v in self.online_users.items() if v['offline_time'] == '---'}
        offline_users = {k: v for k, v in self.online_users.items() if v['offline_time'] != '---'}
        
        embed.add_field(
            name="📈 Overview",
            value=f"**Total Registered:** {total_users}\n"
                 f"**Currently Online:** {len(online_users)}\n"
                 f"**Recently Offline:** {len(offline_users)}",
            inline=True
        )
        
        # Most active users (by login frequency)
        if self.online_users:
            embed.add_field(
                name="🏆 Most Recent Activity",
                value="\n".join([f"<@{uid}>" for uid in list(self.online_users.keys())[:5]]),
                inline=True
            )
        
        embed.set_footer(text="Staff command • Use /force-offline to manage users")
        await interaction.response.send_message(embed=embed, ephemeral=True)

async def setup(bot):
    """Setup function for the cog."""
    await bot.add_cog(RosterCog(bot))