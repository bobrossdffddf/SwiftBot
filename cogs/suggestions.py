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
            value="Use `/help` to see available help topics",
            inline=False
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

async def setup(bot):
    """Setup function for the cog."""
    await bot.add_cog(SuggestionsCog(bot))