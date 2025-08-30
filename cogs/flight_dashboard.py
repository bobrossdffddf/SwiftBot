"""
Active flight dashboard for PTFS ATC24 Discord Bot.
Real-time flight tracking and monitoring system.
"""

import discord
from discord.ext import commands, tasks
from discord import app_commands
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional
import asyncio

from utils.logger import log_command_usage

class FlightDashboardCog(commands.Cog):
    """Active flight dashboard and monitoring system."""
    
    def __init__(self, bot):
        """Initialize the flight dashboard cog."""
        self.bot = bot
        self.logger = self.bot.logger
        self.config = bot.config
        
        # Dashboard tracking
        self.dashboard_messages = {}  # Store per-guild dashboard messages
        self.dashboard_channels = {}  # Store per-guild dashboard channels
        
        # Start dashboard update task (backup timer)
        self.update_dashboard.start()
    
    def cog_unload(self):
        """Clean up when cog is unloaded."""
        self.update_dashboard.cancel()
    
    @app_commands.command(name='flight-dashboard', description='Create/update the active flight dashboard (Admin only)')
    @app_commands.describe(channel='Channel where the dashboard will be displayed')
    async def create_dashboard(self, interaction: discord.Interaction, channel: discord.TextChannel = None):
        """Create or update the flight dashboard."""
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message(
                "❌ You don't have permission to use this command.",
                ephemeral=True
            )
            return
        
        target_channel = channel or interaction.channel
        guild_id = interaction.guild.id
        self.dashboard_channels[guild_id] = target_channel
        
        # Create initial dashboard
        embed = self.create_dashboard_embed()
        
        try:
            # Try to find existing dashboard message
            found_existing = False
            async for message in target_channel.history(limit=50):
                if (message.author == self.bot.user and 
                    message.embeds and 
                    "Flight Dashboard" in message.embeds[0].title):
                    self.dashboard_messages[guild_id] = message
                    await message.edit(embed=embed)
                    found_existing = True
                    break
            
            if not found_existing:
                self.dashboard_messages[guild_id] = await target_channel.send(embed=embed)
            
            await interaction.response.send_message(
                f"✅ Flight dashboard {'updated' if found_existing else 'created'} in {target_channel.mention}",
                ephemeral=True
            )
            
            self.logger.info(f"Flight dashboard {'updated' if found_existing else 'created'} in #{target_channel.name} by {interaction.user}")
            
        except Exception as e:
            await interaction.response.send_message(
                f"❌ Failed to create dashboard: {str(e)}",
                ephemeral=True
            )
            self.logger.error(f"Failed to create flight dashboard: {e}")
    
    def create_dashboard_embed(self) -> discord.Embed:
        """Create the flight dashboard embed."""
        current_time = datetime.now(timezone.utc)
        
        embed = discord.Embed(
            title="✈️ PTFS ATC24 - Active Flight Dashboard",
            description="🔴 **LIVE** • Real-time flight tracking system",
            color=0x00ff41,  # Bright green for live status
            timestamp=current_time
        )
        
        # Get active flights from the flightplan cog
        flightplan_cog = self.bot.get_cog('FlightplanCog')
        self.logger.debug(f"Dashboard debug - Flightplan cog: {flightplan_cog is not None}")
        if flightplan_cog:
            self.logger.debug(f"Dashboard debug - Active flights: {len(flightplan_cog.active_flights) if hasattr(flightplan_cog, 'active_flights') else 'No active_flights attr'}")
        
        if flightplan_cog and hasattr(flightplan_cog, 'active_flights') and flightplan_cog.active_flights:
            active_flights = flightplan_cog.active_flights
            
            # Sort flights by departure time/last update
            min_datetime = datetime.min.replace(tzinfo=timezone.utc)
            sorted_flights = sorted(
                active_flights.items(),
                key=lambda x: x[1].get('last_update', min_datetime),
                reverse=True
            )
            
            # Statistics
            total_active = len(active_flights)
            airlines = set()
            
            for _, flight in active_flights.items():
                # Extract airline from callsign
                callsign = flight.get('callsign', '')
                if '-' in callsign:
                    airline = callsign.split('-')[0]
                    airlines.add(airline)
            
            # Overview field
            embed.add_field(
                name="📊 **Flight Overview**",
                value=f"🟢 **Active Flights:** {total_active}\n"
                     f"🏢 **Airlines Operating:** {len(airlines)}",
                inline=True
            )
            
            # System status
            ws_status = "🟢 Connected" if self.bot.websocket_client and self.bot.websocket_client.connected else "🔴 Disconnected"
            embed.add_field(
                name="🔧 **System Status**",
                value=f"📡 **WebSocket:** {ws_status}\n"
                     f"🤖 **Bot Status:** 🟢 Online\n"
                     f"⚡ **Latency:** {round(self.bot.latency * 1000)}ms",
                inline=True
            )
            
            # Recent activity
            if len(sorted_flights) > 0:
                recent_flight = sorted_flights[0][1]
                last_update = recent_flight.get('last_update')
                time_text = "⏰ Just now"
                
                if last_update:
                    try:
                        # Ensure both datetimes have timezone info
                        if last_update.tzinfo is None:
                            last_update = last_update.replace(tzinfo=timezone.utc)
                        if current_time.tzinfo is None:
                            current_time = current_time.replace(tzinfo=timezone.utc)
                        
                        time_ago = current_time - last_update
                        minutes_ago = int(time_ago.total_seconds() / 60)
                        time_text = f"⏰ {minutes_ago}m ago"
                    except Exception as e:
                        self.logger.error(f"Time calculation error: {e}")
                        time_text = "⏰ Recently"
                
                embed.add_field(
                    name="🕒 **Latest Activity**",
                    value=f"✈️ **{recent_flight.get('callsign', 'Unknown')}**\n"
                         f"📍 {recent_flight.get('departing', recent_flight.get('departure', '???'))} → {recent_flight.get('arriving', recent_flight.get('arrival', '???'))}\n"
                         f"{time_text}",
                    inline=True
                )
            
            # Active flights list (limited to prevent embed size issues)
            if total_active > 0:
                flights_text = ""
                display_count = min(8, len(sorted_flights))  # Show max 8 flights
                
                for i, (callsign, flight) in enumerate(sorted_flights[:display_count]):
                    # Handle both departing/arriving and departure/arrival field names
                    departure = flight.get('departing', flight.get('departure', '???'))
                    arrival = flight.get('arriving', flight.get('arrival', '???'))
                    aircraft = flight.get('aircraft', '???')
                    pilot = flight.get('pilot', 'Unknown')
                    
                    # Truncate pilot name if too long
                    if len(pilot) > 12:
                        pilot = pilot[:12] + "..."
                    
                    flights_text += f"**{callsign}** • {departure}→{arrival} • {aircraft}\n👨‍✈️ {pilot}\n\n"
                
                if total_active > display_count:
                    flights_text += f"*... and {total_active - display_count} more flights*"
                
                embed.add_field(
                    name=f"✈️ **Active Flights** ({total_active})",
                    value=flights_text or "No active flights",
                    inline=False
                )
            
            self.logger.debug(f"Dashboard showing {total_active} flights")
        else:
            embed.add_field(
                name="📊 **Flight Overview**",
                value="🔴 **No Active Flights**\n"
                     f"📡 **Data Source:** {'🟢 Connected' if self.bot.websocket_client and self.bot.websocket_client.connected else '🔴 Disconnected'}\n"
                     f"⏱️ **Waiting for flights...**",
                inline=False
            )
        
        # Footer with update info
        embed.set_footer(
            text="🔄 Auto-updates every 30 seconds • Use /flight-dashboard to refresh",
            icon_url=self.bot.user.display_avatar.url
        )
        
        return embed
    
    async def update_all_dashboards(self):
        """Update all dashboard messages immediately."""
        self.logger.debug(f"Updating {len(self.dashboard_messages)} dashboard(s)")
        for guild_id, message in list(self.dashboard_messages.items()):
            try:
                embed = self.create_dashboard_embed()
                await message.edit(embed=embed)
                self.logger.debug(f"Dashboard updated for guild {guild_id}")
            except discord.NotFound:
                # Dashboard message was deleted
                del self.dashboard_messages[guild_id]
                if guild_id in self.dashboard_channels:
                    del self.dashboard_channels[guild_id]
                self.logger.warning(f"Dashboard message deleted for guild {guild_id}")
            except Exception as e:
                self.logger.error(f"Failed to update dashboard for guild {guild_id}: {e}")
    
    @tasks.loop(minutes=5)
    async def update_dashboard(self):
        """Backup update every 5 minutes (main updates happen on flight events)."""
        await self.update_all_dashboards()
    
    @update_dashboard.before_loop
    async def before_dashboard_update(self):
        """Wait for bot to be ready before starting dashboard updates."""
        await self.bot.wait_until_ready()
    
    @app_commands.command(name='flight-activity', description='Show recent flight activity and statistics')
    async def flight_activity(self, interaction: discord.Interaction):
        """Show detailed flight activity and statistics."""
        await interaction.response.defer()
        
        embed = discord.Embed(
            title="📈 Flight Activity Report",
            color=self.config.EMBED_COLOR,
            timestamp=datetime.utcnow()
        )
        
        # Get data from flightplan cog
        flightplan_cog = self.bot.get_cog('FlightplanCog')
        if flightplan_cog:
            active_count = len(flightplan_cog.active_flights)
            history_count = len(flightplan_cog.flight_history)
            
            # Calculate activity in last hour
            one_hour_ago = datetime.utcnow() - timedelta(hours=1)
            recent_activity = [
                flight for flight in flightplan_cog.flight_history
                if flight.get('completed_time') and flight['completed_time'] > one_hour_ago
            ]
            
            embed.add_field(
                name="📊 Current Statistics",
                value=f"🟢 **Active Flights:** {active_count}\n"
                     f"📜 **Total History:** {history_count}\n"
                     f"⚡ **Last Hour:** {len(recent_activity)} completed",
                inline=True
            )
            
            # Popular routes
            if flightplan_cog.flight_history:
                routes = {}
                for flight in flightplan_cog.flight_history[-50:]:  # Last 50 flights
                    dep = flight.get('departure', '???')
                    arr = flight.get('arrival', '???')
                    route = f"{dep} → {arr}"
                    routes[route] = routes.get(route, 0) + 1
                
                popular_routes = sorted(routes.items(), key=lambda x: x[1], reverse=True)[:5]
                routes_text = ""
                for route, count in popular_routes:
                    routes_text += f"**{route}** • {count} flights\n"
                
                embed.add_field(
                    name="🔥 Popular Routes",
                    value=routes_text or "No data available",
                    inline=True
                )
        
        # WebSocket status
        ws_status = "🟢 Connected" if self.bot.websocket_client and self.bot.websocket_client.connected else "🔴 Disconnected"
        embed.add_field(
            name="🔧 System Health",
            value=f"📡 **Data Feed:** {ws_status}\n"
                 f"🤖 **Bot Uptime:** Online\n"
                 f"⚡ **Response Time:** {round(self.bot.latency * 1000)}ms",
            inline=True
        )
        
        await interaction.followup.send(embed=embed)

async def setup(bot):
    """Setup function for the cog."""
    await bot.add_cog(FlightDashboardCog(bot))