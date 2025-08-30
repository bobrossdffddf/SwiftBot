"""
Flight logging and role reward system for PTFS ATC24 Discord Bot.
"""

import discord
from discord.ext import commands
from discord import app_commands
from datetime import datetime, timezone
from typing import Dict, List, Optional
import json
import os

from utils.logger import log_command_usage

class FlightLogsCog(commands.Cog):
    """Flight logging and role reward management for PTFS ATC24."""
    
    def __init__(self, bot):
        """Initialize the flight logs cog."""
        self.bot = bot
        self.logger = self.bot.logger
        self.config = bot.config
        
        # Storage for flight logs and rewards
        self.logs_file = "data/flight_logs.json"
        self.rewards_file = "data/role_rewards.json"
        
        self.flight_logs = self.load_flight_logs()
        self.role_rewards = self.load_role_rewards()
        
        # Ensure data directory exists
        os.makedirs("data", exist_ok=True)
    
    def load_flight_logs(self) -> Dict:
        """Load flight logs from file."""
        if os.path.exists(self.logs_file):
            try:
                with open(self.logs_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                self.logger.error(f"Error loading flight logs: {e}")
        return {}
    
    def save_flight_logs(self):
        """Save flight logs to file."""
        try:
            with open(self.logs_file, 'w') as f:
                json.dump(self.flight_logs, f, indent=2)
        except Exception as e:
            self.logger.error(f"Error saving flight logs: {e}")
    
    def load_role_rewards(self) -> Dict:
        """Load role rewards configuration from file."""
        if os.path.exists(self.rewards_file):
            try:
                with open(self.rewards_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                self.logger.error(f"Error loading role rewards: {e}")
        return {}
    
    def save_role_rewards(self):
        """Save role rewards configuration to file."""
        try:
            with open(self.rewards_file, 'w') as f:
                json.dump(self.role_rewards, f, indent=2)
        except Exception as e:
            self.logger.error(f"Error saving role rewards: {e}")
    
    def get_user_flight_count(self, user_id: str) -> int:
        """Get total flight count for a user."""
        user_logs = self.flight_logs.get(user_id, {}).get('flights', [])
        return len(user_logs)
    
    def create_progress_bar(self, current: int, target: int, length: int = 10) -> str:
        """Create a visual progress bar."""
        if target <= 0:
            return "[" + "█" * length + "]"
        
        progress = min(current / target, 1.0)
        filled = int(progress * length)
        empty = length - filled
        
        return "[" + "█" * filled + "░" * empty + "]"
    
    @app_commands.command(name='log-flight', description='Log a completed flight')
    @app_commands.describe(
        departure='Departure airport (ICAO code)',
        arrival='Arrival airport (ICAO code)', 
        aircraft='Aircraft type used',
        duration='Flight duration in minutes',
        route='Route flown (optional)',
        callsign='Flight callsign (optional)'
    )
    async def log_flight(
        self, 
        interaction: discord.Interaction, 
        departure: str, 
        arrival: str, 
        aircraft: str,
        duration: int,
        route: str = "Direct",
        callsign: str = None
    ):
        """Log a completed flight."""
        try:
            user_id = str(interaction.user.id)
            current_time = datetime.now(timezone.utc).isoformat()
            
            # Validate inputs
            departure = departure.upper().strip()
            arrival = arrival.upper().strip()
            aircraft = aircraft.upper().strip()
            
            if len(departure) != 4 or len(arrival) != 4:
                await interaction.response.send_message(
                    "❌ Airport codes must be 4 characters (ICAO format, e.g., EGLL, KJFK)",
                    ephemeral=True
                )
                return
            
            if duration <= 0 or duration > 1440:  # Max 24 hours
                await interaction.response.send_message(
                    "❌ Duration must be between 1 and 1440 minutes (24 hours)",
                    ephemeral=True
                )
                return
            
            # Initialize user data if not exists
            if user_id not in self.flight_logs:
                self.flight_logs[user_id] = {
                    'username': interaction.user.display_name,
                    'user_mention': interaction.user.mention,
                    'total_flights': 0,
                    'total_hours': 0,
                    'flights': []
                }
            
            # Create flight entry
            flight_entry = {
                'departure': departure,
                'arrival': arrival,
                'aircraft': aircraft,
                'duration': duration,
                'route': route,
                'callsign': callsign or f"{departure}-{arrival}",
                'logged_time': current_time,
                'distance': self.calculate_distance(departure, arrival)
            }
            
            # Add flight to user's log
            self.flight_logs[user_id]['flights'].append(flight_entry)
            self.flight_logs[user_id]['total_flights'] += 1
            self.flight_logs[user_id]['total_hours'] += duration / 60
            self.flight_logs[user_id]['username'] = interaction.user.display_name
            
            # Save logs
            self.save_flight_logs()
            
            # Check for role rewards
            await self.check_and_award_roles(interaction, user_id)
            
            # Create success embed
            embed = discord.Embed(
                title="✅ Flight Logged Successfully",
                description="🛫 Your flight has been recorded in the system",
                color=0x00ff41,  # Bright green
                timestamp=datetime.utcnow()
            )
            
            embed.add_field(
                name="✈️ Flight Details",
                value=f"🛫 **Route:** {departure} → {arrival}\n"
                     f"✈️ **Aircraft:** {aircraft}\n"
                     f"⏱️ **Duration:** {duration} minutes\n"
                     f"📡 **Callsign:** {flight_entry['callsign']}\n"
                     f"🗺️ **Route:** {route}",
                inline=False
            )
            
            total_flights = self.flight_logs[user_id]['total_flights']
            total_hours = self.flight_logs[user_id]['total_hours']
            
            embed.add_field(
                name="📊 Your Statistics",
                value=f"🛩️ **Total Flights:** {total_flights}\n"
                     f"⏰ **Total Hours:** {total_hours:.1f}\n"
                     f"📈 **Average Flight:** {total_hours/total_flights*60:.0f} min" if total_flights > 0 else "N/A",
                inline=True
            )
            
            # Check next milestone
            next_milestone = self.get_next_milestone(user_id)
            if next_milestone:
                progress_bar = self.create_progress_bar(total_flights, next_milestone['flights'])
                embed.add_field(
                    name="🎯 Next Milestone",
                    value=f"🏆 **{next_milestone['flights']} flights** → {next_milestone['role_name']}\n"
                         f"📊 {progress_bar} {total_flights}/{next_milestone['flights']}",
                    inline=True
                )
            
            embed.set_footer(text=f"Flight #{total_flights} logged by {interaction.user.display_name}")
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
            self.logger.info(f"Flight logged: {departure}-{arrival} by {interaction.user} (Total: {total_flights})")
            
        except Exception as e:
            self.logger.error(f"Error in log-flight command: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message("❌ An error occurred while logging your flight.", ephemeral=True)
    
    def calculate_distance(self, departure: str, arrival: str) -> int:
        """Calculate approximate distance between airports (simplified)."""
        # This is a simplified distance calculation
        # In a real implementation, you'd use actual airport coordinates
        airport_distances = {
            ('EGLL', 'KJFK'): 3450, ('KJFK', 'EGLL'): 3450,
            ('EGLL', 'LFPG'): 215, ('LFPG', 'EGLL'): 215,
            ('KJFK', 'KLAX'): 2475, ('KLAX', 'KJFK'): 2475,
        }
        
        key = (departure, arrival)
        reverse_key = (arrival, departure)
        
        if key in airport_distances:
            return airport_distances[key]
        elif reverse_key in airport_distances:
            return airport_distances[reverse_key]
        else:
            # Default distance calculation based on airport codes
            return abs(hash(departure) - hash(arrival)) % 1000 + 100
    
    def get_next_milestone(self, user_id: str) -> Optional[Dict]:
        """Get the next role milestone for a user."""
        current_flights = self.get_user_flight_count(user_id)
        
        # Sort rewards by flight count
        sorted_rewards = sorted(self.role_rewards.items(), key=lambda x: x[1]['flights'])
        
        for reward_id, reward_data in sorted_rewards:
            if current_flights < reward_data['flights']:
                return {
                    'flights': reward_data['flights'],
                    'role_name': reward_data['role_name'],
                    'role_id': reward_data['role_id']
                }
        
        return None
    
    async def check_and_award_roles(self, interaction: discord.Interaction, user_id: str):
        """Check if user qualifies for any role rewards and award them."""
        current_flights = self.get_user_flight_count(user_id)
        
        for reward_id, reward_data in self.role_rewards.items():
            required_flights = reward_data['flights']
            role_id = reward_data['role_id']
            
            if current_flights >= required_flights:
                # Check if user already has this role
                member = interaction.guild.get_member(interaction.user.id)
                if member:
                    role = interaction.guild.get_role(role_id)
                    if role and role not in member.roles:
                        try:
                            await member.add_roles(role)
                            
                            # Send role award notification
                            embed = discord.Embed(
                                title="🎉 Role Reward Earned!",
                                description=f"Congratulations! You've earned the **{role.name}** role for completing {required_flights} flights!",
                                color=0x00ff00
                            )
                            
                            try:
                                await interaction.followup.send(embed=embed, ephemeral=True)
                            except:
                                # If followup fails, try sending to channel
                                await interaction.channel.send(f"🎉 {interaction.user.mention} earned the **{role.name}** role for {required_flights} flights!")
                            
                            self.logger.info(f"Role awarded: {role.name} to {interaction.user} for {current_flights} flights")
                            
                        except Exception as e:
                            self.logger.error(f"Failed to award role {role.name} to {interaction.user}: {e}")
    
    @app_commands.command(name='flight-stats', description='View your flight statistics')
    async def flight_stats(self, interaction: discord.Interaction, pilot: discord.Member = None):
        """View flight statistics for yourself or another pilot."""
        target_user = pilot or interaction.user
        user_id = str(target_user.id)
        
        if user_id not in self.flight_logs:
            embed = discord.Embed(
                title="📊 Flight Statistics",
                description=f"{target_user.display_name} has not logged any flights yet.",
                color=self.config.WARNING_COLOR
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        user_data = self.flight_logs[user_id]
        total_flights = user_data['total_flights']
        total_hours = user_data['total_hours']
        
        embed = discord.Embed(
            title=f"📊 Flight Statistics - {target_user.display_name}",
            color=self.config.EMBED_COLOR,
            timestamp=datetime.utcnow()
        )
        
        embed.add_field(
            name="✈️ Overview",
            value=f"**Total Flights:** {total_flights}\n"
                 f"**Total Hours:** {total_hours:.1f}\n"
                 f"**Average Flight:** {total_hours/total_flights*60:.0f} minutes" if total_flights > 0 else "N/A",
            inline=True
        )
        
        # Recent flights
        recent_flights = user_data['flights'][-5:]
        if recent_flights:
            recent_text = ""
            for flight in reversed(recent_flights):
                recent_text += f"**{flight['departure']} → {flight['arrival']}** ({flight['aircraft']})\n"
            
            embed.add_field(
                name="🕒 Recent Flights",
                value=recent_text,
                inline=True
            )
        
        # Check next milestone
        next_milestone = self.get_next_milestone(user_id)
        if next_milestone:
            embed.add_field(
                name="🎯 Next Milestone",
                value=f"**{next_milestone['flights']} flights** → {next_milestone['role_name']}\n"
                     f"Progress: {total_flights}/{next_milestone['flights']}",
                inline=False
            )
        
        embed.set_thumbnail(url=target_user.display_avatar.url)
        embed.set_footer(text="Use /log-flight to add new flights")
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @app_commands.command(name='set-role-reward', description='Configure role rewards for flight milestones (Admin only)')
    @app_commands.describe(
        role='Role to award',
        flights='Number of flights required to earn this role'
    )
    async def set_role_reward(self, interaction: discord.Interaction, role: discord.Role, flights: int):
        """Configure role rewards for flight milestones."""
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message(
                "❌ You don't have permission to use this command.",
                ephemeral=True
            )
            return
        
        if flights <= 0:
            await interaction.response.send_message(
                "❌ Number of flights must be greater than 0.",
                ephemeral=True
            )
            return
        
        # Save role reward
        reward_id = str(role.id)
        self.role_rewards[reward_id] = {
            'role_id': role.id,
            'role_name': role.name,
            'flights': flights,
            'created_by': str(interaction.user.id),
            'created_at': datetime.utcnow().isoformat()
        }
        
        self.save_role_rewards()
        
        embed = discord.Embed(
            title="✅ Role Reward Configured",
            description=f"**{role.name}** will be awarded to pilots who complete **{flights} flights**.",
            color=self.config.EMBED_COLOR
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
        self.logger.info(f"Role reward configured: {role.name} for {flights} flights by {interaction.user}")
    
    @app_commands.command(name='role-rewards', description='View all configured role rewards (Admin only)')
    async def view_role_rewards(self, interaction: discord.Interaction):
        """View all configured role rewards."""
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message(
                "❌ You don't have permission to use this command.",
                ephemeral=True
            )
            return
        
        if not self.role_rewards:
            embed = discord.Embed(
                title="📋 Role Rewards",
                description="No role rewards have been configured yet.",
                color=self.config.WARNING_COLOR
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        embed = discord.Embed(
            title="📋 Configured Role Rewards",
            description="Current flight milestone rewards",
            color=self.config.EMBED_COLOR
        )
        
        # Sort by flight count
        sorted_rewards = sorted(self.role_rewards.items(), key=lambda x: x[1]['flights'])
        
        for reward_id, reward_data in sorted_rewards:
            role = interaction.guild.get_role(reward_data['role_id'])
            role_name = role.name if role else "Role Not Found"
            
            embed.add_field(
                name=f"✈️ {reward_data['flights']} Flights",
                value=f"**Role:** {role_name}\n**Status:** {'Active' if role else 'Inactive'}",
                inline=True
            )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

async def setup(bot):
    """Setup function for the cog."""
    await bot.add_cog(FlightLogsCog(bot))