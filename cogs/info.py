"""
Info commands cog for PTFS ATC24 Discord Bot.
Contains rules, help, training, and resources commands.
"""

import discord
from discord.ext import commands
from discord import app_commands
from typing import Dict, List
import json

from utils.logger import log_command_usage

class InfoCog(commands.Cog):
    """Information commands for rules, help, training, and resources."""
    
    def __init__(self, bot):
        """Initialize the info cog."""
        self.bot = bot
        self.logger = self.bot.logger
        self.config = bot.config
        
        # Customizable content - you can modify these sections
        self.rules_content = {
            "title": "📋 PTFS ATC24 Server Rules",
            "description": "Please follow these rules to ensure everyone has a great experience:",
            "rules": [
                "**Rule 1:** Add your first rule here",
                "**Rule 2:** Add your second rule here", 
                "**Rule 3:** Add your third rule here",
                "**Rule 4:** Add your fourth rule here",
                "**Rule 5:** Add your fifth rule here"
            ],
            "footer": "Breaking these rules may result in warnings or removal from the server."
        }
        
        self.help_sections = {
            "main": {
                "title": "❓ PTFS ATC24 Help Center",
                "description": "Welcome to the help center! Choose a category below:",
                "sections": [
                    {"name": "🛫 Flight Operations", "value": "Learn about flight planning, procedures, and operations", "emoji": "✈️"},
                    {"name": "📊 Statistics & Tracking", "value": "View your flight stats, airline rankings, and performance", "emoji": "📈"},
                    {"name": "🎓 Training Resources", "value": "Access training materials and certification programs", "emoji": "📚"},
                    {"name": "⚙️ Bot Commands", "value": "Complete list of available bot commands and usage", "emoji": "🤖"},
                    {"name": "❓ FAQ", "value": "Frequently asked questions and common issues", "emoji": "💡"}
                ]
            },
            "flight_ops": {
                "title": "✈️ Flight Operations Help",
                "description": "Everything you need to know about flight operations:",
                "content": [
                    "**Flight Planning:** Add your flight planning help here",
                    "**Procedures:** Add your procedures help here",
                    "**Communications:** Add your communications help here"
                ]
            },
            "statistics": {
                "title": "📈 Statistics Help", 
                "description": "Learn about stats and tracking:",
                "content": [
                    "**Personal Stats:** Add personal stats help here",
                    "**Airline Rankings:** Add airline rankings help here", 
                    "**Performance Tracking:** Add performance tracking help here"
                ]
            },
            "training": {
                "title": "📚 Training Help",
                "description": "Training and certification information:",
                "content": [
                    "**Getting Started:** Add getting started help here",
                    "**Certification Programs:** Add certification help here",
                    "**Advanced Training:** Add advanced training help here"
                ]
            },
            "commands": {
                "title": "🤖 Bot Commands Help",
                "description": "Complete list of bot commands:",
                "content": [
                    f"**{self.config.COMMAND_PREFIX}flight** - Flight tracking commands",
                    f"**{self.config.COMMAND_PREFIX}stats** - Statistics commands", 
                    f"**{self.config.COMMAND_PREFIX}rules** - View server rules",
                    f"**{self.config.COMMAND_PREFIX}help** - This help system",
                    f"**{self.config.COMMAND_PREFIX}training** - Training resources",
                    f"**{self.config.COMMAND_PREFIX}resources** - Useful resources"
                ]
            },
            "faq": {
                "title": "💡 Frequently Asked Questions",
                "description": "Common questions and answers:",
                "content": [
                    "**Q: Add your first FAQ question here?**\nA: Add your first FAQ answer here",
                    "**Q: Add your second FAQ question here?**\nA: Add your second FAQ answer here",
                    "**Q: Add your third FAQ question here?**\nA: Add your third FAQ answer here"
                ]
            }
        }
        
        self.training_content = {
            "title": "🎓 PTFS ATC24 Training Center",
            "description": "Comprehensive training resources for all skill levels:",
            "categories": [
                {
                    "name": "👶 Beginner Training",
                    "description": "Perfect for new pilots getting started",
                    "guides": [
                        "**Getting Started Guide:** Add your getting started content here",
                        "**Basic Flight Operations:** Add your basic flight ops content here",
                        "**Communication Basics:** Add your communication basics here"
                    ]
                },
                {
                    "name": "✈️ Intermediate Training", 
                    "description": "For pilots ready to advance their skills",
                    "guides": [
                        "**Advanced Procedures:** Add your advanced procedures here",
                        "**Weather Operations:** Add your weather operations content here",
                        "**Emergency Procedures:** Add your emergency procedures here"
                    ]
                },
                {
                    "name": "🏆 Advanced Training",
                    "description": "Expert-level training and certifications", 
                    "guides": [
                        "**Instructor Certification:** Add your instructor cert content here",
                        "**Advanced Weather:** Add your advanced weather content here",
                        "**Leadership Training:** Add your leadership training here"
                    ]
                }
            ],
            "footer": "Complete training modules to earn certifications and unlock new opportunities!"
        }
        
        self.resources_content = {
            "title": "📚 PTFS ATC24 Resources",
            "description": "Essential resources for PTFS pilots and staff:",
            "categories": [
                {
                    "name": "📖 Documentation",
                    "items": [
                        "**Official Handbook:** Add your handbook link/info here",
                        "**Procedures Manual:** Add your procedures manual here", 
                        "**Quick Reference Cards:** Add your quick reference here"
                    ]
                },
                {
                    "name": "🔗 Useful Links",
                    "items": [
                        "**PTFS Website:** Add your website link here",
                        "**Community Discord:** Add your community discord here",
                        "**Support Center:** Add your support center here"
                    ]
                },
                {
                    "name": "🛠️ Tools & Utilities", 
                    "items": [
                        "**Flight Planner:** Add your flight planner here",
                        "**Weather Tools:** Add your weather tools here",
                        "**Performance Calculator:** Add your performance calc here"
                    ]
                },
                {
                    "name": "📱 Mobile Apps",
                    "items": [
                        "**PTFS Mobile:** Add your mobile app info here",
                        "**Weather App:** Add your weather app info here",
                        "**Navigation Tools:** Add your navigation tools here"
                    ]
                }
            ],
            "footer": "These resources are regularly updated. Bookmark this channel for quick access!"
        }
    
    @app_commands.command(name='rules', description='Display server rules')
    @app_commands.checks.cooldown(1, 10)
    async def show_rules(self, interaction: discord.Interaction):
        """Display server rules."""
        # log_command_usage(interaction, 'rules')
        
        embed = discord.Embed(
            title=self.rules_content["title"],
            description=self.rules_content["description"],
            color=self.config.EMBED_COLOR
        )
        
        rules_text = "\n\n".join(self.rules_content["rules"])
        embed.add_field(name="Rules", value=rules_text, inline=False)
        
        if self.rules_content["footer"]:
            embed.set_footer(text=self.rules_content["footer"])
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name='help', description='Display help information with navigation buttons')
    @app_commands.describe(section='Choose a specific help section')
    @app_commands.choices(section=[
        app_commands.Choice(name='Flight Operations', value='flight_ops'),
        app_commands.Choice(name='Statistics', value='statistics'),
        app_commands.Choice(name='Training', value='training'),
        app_commands.Choice(name='Commands', value='commands'),
        app_commands.Choice(name='FAQ', value='faq')
    ])
    @app_commands.checks.cooldown(1, 5)
    async def help_command(self, interaction: discord.Interaction, section: str = None):
        """Display help information with navigation buttons."""
        # log_command_usage(interaction, f'help {section or "main"}')
        
        if section and section in self.help_sections:
            section_data = self.help_sections[section]
            embed = discord.Embed(
                title=section_data["title"],
                description=section_data["description"],
                color=self.config.EMBED_COLOR
            )
            
            if "content" in section_data:
                content_text = "\n\n".join(section_data["content"])
                embed.add_field(name="Information", value=content_text, inline=False)
            
            # Add back button
            view = HelpNavigationView(self.help_sections)
            embed.set_footer(text="Use the buttons below to navigate or return to main menu")
            await interaction.response.send_message(embed=embed, view=view)
        else:
            # Show main help menu
            main_data = self.help_sections["main"]
            embed = discord.Embed(
                title=main_data["title"],
                description=main_data["description"], 
                color=self.config.EMBED_COLOR
            )
            
            for section in main_data["sections"]:
                embed.add_field(
                    name=section["name"],
                    value=section["value"],
                    inline=False
                )
            
            view = HelpNavigationView(self.help_sections)
            await interaction.response.send_message(embed=embed, view=view)
    
    @app_commands.command(name='training', description='Display training resources')
    @app_commands.checks.cooldown(1, 10)
    async def show_training(self, interaction: discord.Interaction):
        """Display training resources."""
        # log_command_usage(interaction, 'training')
        
        embed = discord.Embed(
            title=self.training_content["title"],
            description=self.training_content["description"],
            color=self.config.EMBED_COLOR
        )
        
        for category in self.training_content["categories"]:
            guides_text = "\n".join(category["guides"])
            embed.add_field(
                name=category["name"],
                value=f"{category['description']}\n\n{guides_text}",
                inline=False
            )
        
        if self.training_content["footer"]:
            embed.set_footer(text=self.training_content["footer"])
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name='resources', description='Display useful resources')
    @app_commands.checks.cooldown(1, 10)
    async def show_resources(self, interaction: discord.Interaction):
        """Display useful resources."""
        # log_command_usage(interaction, 'resources')
        
        embed = discord.Embed(
            title=self.resources_content["title"],
            description=self.resources_content["description"],
            color=self.config.EMBED_COLOR
        )
        
        for category in self.resources_content["categories"]:
            items_text = "\n".join(category["items"])
            embed.add_field(
                name=category["name"],
                value=items_text,
                inline=False
            )
        
        if self.resources_content["footer"]:
            embed.set_footer(text=self.resources_content["footer"])
        
        await interaction.response.send_message(embed=embed)

class HelpNavigationView(discord.ui.View):
    """View for help command navigation buttons."""
    
    def __init__(self, help_sections):
        super().__init__(timeout=300)
        self.help_sections = help_sections
        self.message = None
    
    @discord.ui.button(label='✈️ Flight Ops', style=discord.ButtonStyle.primary, emoji='✈️')
    async def flight_ops_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.show_section(interaction, 'flight_ops')
    
    @discord.ui.button(label='📈 Statistics', style=discord.ButtonStyle.primary, emoji='📊')
    async def statistics_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.show_section(interaction, 'statistics')
    
    @discord.ui.button(label='📚 Training', style=discord.ButtonStyle.primary, emoji='🎓')
    async def training_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.show_section(interaction, 'training')
    
    @discord.ui.button(label='🤖 Commands', style=discord.ButtonStyle.primary, emoji='⚙️')
    async def commands_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.show_section(interaction, 'commands')
    
    @discord.ui.button(label='💡 FAQ', style=discord.ButtonStyle.primary, emoji='❓')
    async def faq_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.show_section(interaction, 'faq')
    
    @discord.ui.button(label='🏠 Main Menu', style=discord.ButtonStyle.secondary, row=1)
    async def main_menu_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.show_section(interaction, 'main')
    
    async def show_section(self, interaction: discord.Interaction, section_key: str):
        """Show a specific help section."""
        section_data = self.help_sections[section_key]
        
        embed = discord.Embed(
            title=section_data["title"],
            description=section_data["description"],
            color=0x00ff00
        )
        
        if section_key == 'main':
            for section in section_data["sections"]:
                embed.add_field(
                    name=section["name"],
                    value=section["value"], 
                    inline=False
                )
        else:
            if "content" in section_data:
                content_text = "\n\n".join(section_data["content"])
                embed.add_field(name="Information", value=content_text, inline=False)
        
        embed.set_footer(text="Use the buttons below to navigate between sections")
        await interaction.response.edit_message(embed=embed, view=self)
    
    async def on_timeout(self):
        """Disable buttons when view times out."""
        for item in self.children:
            item.disabled = True
        
        if self.message:
            try:
                await self.message.edit(view=self)
            except discord.NotFound:
                pass

async def setup(bot):
    """Setup function for the cog."""
    await bot.add_cog(InfoCog(bot))