"""
Suggestions and additional features for PTFS ATC24 Discord Bot.
"""

import discord
from discord.ext import commands
from discord import app_commands
from datetime import datetime
from typing import Dict, List

class SuggestionsCog(commands.Cog):
    """Additional features and suggestions for the bot."""
    
    def __init__(self, bot):
        """Initialize the suggestions cog."""
        self.bot = bot
        self.logger = self.bot.logger
        self.config = bot.config
    
    @app_commands.command(name='features', description='View all available bot features and commands')
    async def show_features(self, interaction: discord.Interaction):
        """Show all available bot features."""
        embed = discord.Embed(
            title="🚀 PTFS ATC24 Bot Features",
            description="Complete list of available features and commands",
            color=0x00ff41,
            timestamp=datetime.utcnow()
        )
        
        # Flight Operations
        embed.add_field(
            name="✈️ Flight Operations",
            value="• `/log-flight` - Log completed flights\n"
                 "• `/flight-stats` - View flight statistics\n"
                 "• `/flight-dashboard` - Live flight tracking\n"
                 "• `/flight-activity` - Flight activity report",
            inline=False
        )
        
        # Roster Management
        embed.add_field(
            name="📋 Roster Management",
            value="• `/online` - Log yourself online/offline\n"
                 "• `/roster` - View current roster\n"
                 "• `/force-offline` - Force user offline (Staff)\n"
                 "• `/roster-stats` - Roster statistics (Staff)",
            inline=False
        )
        
        # Admin Commands
        embed.add_field(
            name="🔧 Admin Commands",
            value="• `/set-channel` - Configure bot channels\n"
                 "• `/set-role-reward` - Configure flight rewards\n"
                 "• `/role-rewards` - View reward settings\n"
                 "• `/clear-roster` - Clear roster entries",
            inline=False
        )
        
        # Upcoming Features
        embed.add_field(
            name="🔮 Suggested Future Features",
            value="• Weather integration for airports\n"
                 "• Flight plan filing system\n"
                 "• ATC shift scheduling\n"
                 "• Pilot certification tracking\n"
                 "• Event management system",
            inline=False
        )
        
        embed.set_footer(text="Use the commands to explore all features!")
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @app_commands.command(name='suggest-feature', description='Suggest a new feature for the bot')
    @app_commands.describe(feature='Your feature suggestion')
    async def suggest_feature(self, interaction: discord.Interaction, feature: str):
        """Allow users to suggest new features."""
        embed = discord.Embed(
            title="💡 Feature Suggestion Received",
            description=f"**Suggestion:** {feature}\n\n"
                       f"**From:** {interaction.user.mention}\n"
                       f"**Time:** <t:{int(datetime.utcnow().timestamp())}:F>",
            color=0xffaa00
        )
        
        # Log the suggestion
        self.logger.info(f"Feature suggestion from {interaction.user}: {feature}")
        
        await interaction.response.send_message(
            "✅ Your feature suggestion has been recorded! Thank you for helping improve the bot.",
            ephemeral=True
        )
        
        # Try to send to a suggestions channel if configured
        # This could be expanded to save suggestions to a file or database
    
    @app_commands.command(name='help-quick', description='Quick help for new users')
    async def quick_help(self, interaction: discord.Interaction):
        """Quick help guide for new users."""
        embed = discord.Embed(
            title="🆘 Quick Start Guide",
            description="Get started with the PTFS ATC24 bot in just a few steps!",
            color=0x0099ff
        )
        
        embed.add_field(
            name="1️⃣ Join the Roster",
            value="Use `/online` to log yourself as online and appear on the roster",
            inline=False
        )
        
        embed.add_field(
            name="2️⃣ Log Your Flights",
            value="After completing a flight, use `/log-flight` to record it and track your progress",
            inline=False
        )
        
        embed.add_field(
            name="3️⃣ View the Dashboard",
            value="Ask an admin to set up `/flight-dashboard` to see live flight activity",
            inline=False
        )
        
        embed.add_field(
            name="4️⃣ Earn Rewards",
            value="Admins can set up role rewards - keep flying to unlock new roles!",
            inline=False
        )
        
        embed.add_field(
            name="📚 Need More Help?",
            value="Use `/features` to see all available commands",
            inline=False
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

async def setup(bot):
    """Setup function for the cog."""
    await bot.add_cog(SuggestionsCog(bot))