"""
Info commands cog for PTFS ATC24 Discord Bot.
Contains rules, help, training, and resources commands that read from folders.
"""

import discord
from discord.ext import commands
from discord import app_commands
from typing import Dict, List
import os
import json

from utils.logger import log_command_usage

class InfoCog(commands.Cog):
    """Information commands for rules, help, training, and resources."""
    
    def __init__(self, bot):
        """Initialize the info cog."""
        self.bot = bot
        self.logger = self.bot.logger
        self.config = bot.config
        
        # Content directories
        self.content_dirs = {
            'rules': 'content/rules',
            'help': 'content/help', 
            'training': 'content/training',
            'resources': 'content/resources'
        }
    
    def get_files_from_folder(self, folder_path: str) -> List[Dict[str, str]]:
        """Get all .txt files from a folder and return their info."""
        files = []
        if os.path.exists(folder_path):
            for filename in os.listdir(folder_path):
                if filename.endswith('.txt'):
                    name = filename[:-4]  # Remove .txt extension
                    # Convert underscores to spaces and title case
                    display_name = name.replace('_', ' ').title()
                    files.append({
                        'filename': filename,
                        'name': name,
                        'display_name': display_name,
                        'path': os.path.join(folder_path, filename)
                    })
        return sorted(files, key=lambda x: x['display_name'])
    
    def read_file_content(self, file_path: str) -> str:
        """Read content from a text file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            self.logger.error(f"Error reading file {file_path}: {e}")
            return "Error loading content."
    
    @app_commands.command(name='rules', description='Display server rules')
    @app_commands.checks.cooldown(1, 10)
    async def show_rules(self, interaction: discord.Interaction):
        """Display server rules."""
        # log_command_usage(interaction, 'rules')
        
        files = self.get_files_from_folder(self.content_dirs['rules'])
        
        if not files:
            embed = discord.Embed(
                title="📋 Server Rules",
                description="No rules files found. Please contact an administrator.",
                color=self.config.ERROR_COLOR
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        if len(files) == 1:
            # Only one file, show it directly
            content = self.read_file_content(files[0]['path'])
            embed = discord.Embed(
                title="📋 Server Rules",
                description=content,
                color=self.config.EMBED_COLOR
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        else:
            # Multiple files, show selection
            embed = discord.Embed(
                title="📋 Server Rules",
                description="Select which rules to view:",
                color=self.config.EMBED_COLOR
            )
            
            view = FileSelectionView(files, 'rules', self.config.EMBED_COLOR, self.read_file_content)
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
    
    @app_commands.command(name='help', description='Display help information')
    @app_commands.checks.cooldown(1, 5)
    async def help_command(self, interaction: discord.Interaction):
        """Display help information with navigation buttons."""
        # log_command_usage(interaction, 'help')
        
        files = self.get_files_from_folder(self.content_dirs['help'])
        
        if not files:
            embed = discord.Embed(
                title="❓ Help Center",
                description="No help files found. Please contact an administrator.",
                color=self.config.ERROR_COLOR
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        if len(files) == 1:
            # Only one file, show it directly
            content = self.read_file_content(files[0]['path'])
            embed = discord.Embed(
                title="❓ Help Center",
                description=content,
                color=self.config.EMBED_COLOR
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        else:
            # Multiple files, show selection
            embed = discord.Embed(
                title="❓ Help Center",
                description="Select which help topic to view:",
                color=self.config.EMBED_COLOR
            )
            
            view = FileSelectionView(files, 'help', self.config.EMBED_COLOR, self.read_file_content)
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
    
    @app_commands.command(name='training', description='Display training resources')
    @app_commands.checks.cooldown(1, 10)
    async def show_training(self, interaction: discord.Interaction):
        """Display training resources."""
        # log_command_usage(interaction, 'training')
        
        files = self.get_files_from_folder(self.content_dirs['training'])
        
        if not files:
            embed = discord.Embed(
                title="🎓 Training Center",
                description="No training files found. Please contact an administrator.",
                color=self.config.ERROR_COLOR
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        if len(files) == 1:
            # Only one file, show it directly
            content = self.read_file_content(files[0]['path'])
            embed = discord.Embed(
                title="🎓 Training Center",
                description=content,
                color=self.config.EMBED_COLOR
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        else:
            # Multiple files, show selection
            embed = discord.Embed(
                title="🎓 Training Center",
                description="Select which training guide to view:",
                color=self.config.EMBED_COLOR
            )
            
            view = FileSelectionView(files, 'training', self.config.EMBED_COLOR, self.read_file_content)
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
    
    @app_commands.command(name='resources', description='Display useful resources')
    @app_commands.checks.cooldown(1, 10)
    async def show_resources(self, interaction: discord.Interaction):
        """Display useful resources."""
        # log_command_usage(interaction, 'resources')
        
        files = self.get_files_from_folder(self.content_dirs['resources'])
        
        if not files:
            embed = discord.Embed(
                title="📚 Resources",
                description="No resource files found. Please contact an administrator.",
                color=self.config.ERROR_COLOR
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        if len(files) == 1:
            # Only one file, show it directly
            content = self.read_file_content(files[0]['path'])
            embed = discord.Embed(
                title="📚 Resources",
                description=content,
                color=self.config.EMBED_COLOR
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        else:
            # Multiple files, show selection
            embed = discord.Embed(
                title="📚 Resources",
                description="Select which resources to view:",
                color=self.config.EMBED_COLOR
            )
            
            view = FileSelectionView(files, 'resources', self.config.EMBED_COLOR, self.read_file_content)
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

class FileSelectionView(discord.ui.View):
    """View for selecting files to display."""
    
    def __init__(self, files: List[Dict[str, str]], category: str, embed_color: int, read_function):
        super().__init__(timeout=300)
        self.files = files
        self.category = category
        self.embed_color = embed_color
        self.read_function = read_function
        
        # Add buttons for each file (max 25 buttons per view)
        for i, file_info in enumerate(files[:25]):
            button = FileButton(file_info, self.embed_color, self.read_function, self.get_category_emoji())
            self.add_item(button)
    
    def get_category_emoji(self) -> str:
        """Get emoji for category."""
        emojis = {
            'rules': '📋',
            'help': '❓',
            'training': '🎓',
            'resources': '📚'
        }
        return emojis.get(self.category, '📄')
    
    async def on_timeout(self):
        """Disable buttons when view times out."""
        for item in self.children:
            item.disabled = True

class FileButton(discord.ui.Button):
    """Button for selecting a specific file."""
    
    def __init__(self, file_info: Dict[str, str], embed_color: int, read_function, emoji: str):
        super().__init__(
            label=file_info['display_name'],
            style=discord.ButtonStyle.primary,
            emoji=emoji
        )
        self.file_info = file_info
        self.embed_color = embed_color
        self.read_function = read_function
    
    async def callback(self, interaction: discord.Interaction):
        """Handle button click."""
        content = self.read_function(self.file_info['path'])
        
        embed = discord.Embed(
            title=f"{self.emoji} {self.file_info['display_name']}",
            description=content,
            color=self.embed_color
        )
        
        # Create a new view with a back button
        view = BackButtonView()
        await interaction.response.edit_message(embed=embed, view=view)

class BackButtonView(discord.ui.View):
    """View with just a back button."""
    
    def __init__(self):
        super().__init__(timeout=300)
    
    @discord.ui.button(label='← Back to Menu', style=discord.ButtonStyle.secondary)
    async def back_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Go back to the file selection menu."""
        embed = discord.Embed(
            title="Session Expired",
            description="Please use the command again to view the file selection menu.",
            color=0x888888
        )
        await interaction.response.edit_message(embed=embed, view=None)
    
    async def on_timeout(self):
        """Disable buttons when view times out."""
        for item in self.children:
            item.disabled = True

async def setup(bot):
    """Setup function for the cog."""
    await bot.add_cog(InfoCog(bot))