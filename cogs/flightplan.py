"""
Flightplan management cog for PTFS ATC24 Discord Bot.
"""

import asyncio
import discord
from discord.ext import commands, tasks
from datetime import datetime, timedelta, timezone
import json
from typing import Optional, Dict, List, Any

from utils.formatters import format_flightplan_embed, format_airport_status
from utils.logger import log_command_usage, log_error_with_context

class FlightplanCog(commands.Cog):
    """Cog for managing flightplan data and flight tracking."""
    
    def __init__(self, bot):
        """Initialize the flightplan cog."""
        self.bot = bot
        self.logger = self.bot.logger
        self.config = bot.config
        
        # In-memory storage for active flights
        self.active_flights: Dict[str, Dict[str, Any]] = {}
        self.flight_history: List[Dict[str, Any]] = []
        
        # Message rate limiting
        self.last_update_time = datetime.utcnow()
        self.update_count = 0
        
        # Start cleanup task
        self.cleanup_old_flights.start()
    
    def cog_unload(self):
        """Clean up when cog is unloaded."""
        self.cleanup_old_flights.cancel()
    
    @commands.group(name='flight', aliases=['fp'])
    async def flight_group(self, ctx):
        """Flight-related commands."""
        if ctx.invoked_subcommand is None:
            embed = discord.Embed(
                title="✈️ Flight Commands",
                description="Available flight tracking commands",
                color=self.config.EMBED_COLOR
            )
            
            embed.add_field(
                name=f"`{self.config.COMMAND_PREFIX}flight list`",
                value="Show all active flights",
                inline=False
            )
            
            embed.add_field(
                name=f"`{self.config.COMMAND_PREFIX}flight info <callsign>`",
                value="Get detailed flight information",
                inline=False
            )
            
            embed.add_field(
                name=f"`{self.config.COMMAND_PREFIX}flight track <callsign>`",
                value="Track a specific flight",
                inline=False
            )
            
            embed.add_field(
                name=f"`{self.config.COMMAND_PREFIX}flight history`",
                value="Show recent flight history",
                inline=False
            )
            
            await ctx.send(embed=embed)
    
    @flight_group.command(name='list', aliases=['active'])
    @commands.cooldown(1, 10, commands.BucketType.channel)
    async def list_flights(self, ctx):
        """List all active flights."""
        log_command_usage(ctx, 'flight list')
        
        if not self.active_flights:
            embed = discord.Embed(
                title="✈️ Active Flights",
                description="No active flights at this time.",
                color=self.config.WARNING_COLOR
            )
            await ctx.send(embed=embed)
            return
        
        # Create paginated flight list
        flights_per_page = 10
        flight_list = list(self.active_flights.values())
        total_pages = (len(flight_list) + flights_per_page - 1) // flights_per_page
        
        embed = discord.Embed(
            title=f"✈️ Active Flights ({len(flight_list)})",
            color=self.config.EMBED_COLOR,
            timestamp=datetime.utcnow()
        )
        
        # Show first page
        page_flights = flight_list[:flights_per_page]
        
        for flight in page_flights:
            callsign = flight.get('callsign', 'Unknown')
            departure = flight.get('departure', '???')
            arrival = flight.get('arrival', '???')
            status = flight.get('status', 'Unknown')
            pilot = flight.get('pilot', 'Unknown')
            
            embed.add_field(
                name=f"✈️ {callsign}",
                value=f"{departure} → {arrival}\n👨‍✈️ {pilot}\n📊 {status}",
                inline=True
            )
        
        if total_pages > 1:
            embed.set_footer(text=f"Page 1/{total_pages} • Use reactions to navigate")
        
        message = await ctx.send(embed=embed)
        
        # Add pagination reactions if needed
        if total_pages > 1:
            await message.add_reaction("⬅️")
            await message.add_reaction("➡️")
    
    @flight_group.command(name='info', aliases=['details'])
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def flight_info(self, ctx, callsign: str):
        """Get detailed information about a specific flight."""
        log_command_usage(ctx, f'flight info {callsign}')
        
        callsign = callsign.upper()
        flight = self.active_flights.get(callsign)
        
        if not flight:
            embed = discord.Embed(
                title="❌ Flight Not Found",
                description=f"No active flight found with callsign `{callsign}`",
                color=self.config.ERROR_COLOR
            )
            await ctx.send(embed=embed)
            return
        
        # Create detailed flight embed
        embed = format_flightplan_embed(flight)
        if embed:
            # Add additional details
            filed_time = flight.get('filed_time')
            if filed_time:
                embed.add_field(
                    name="📝 Filed",
                    value=f"<t:{int(filed_time.timestamp())}:f>",
                    inline=True
                )
            
            flight_time = flight.get('flight_time', 0)
            if flight_time > 0:
                hours, remainder = divmod(flight_time, 3600)
                minutes = remainder // 60
                embed.add_field(
                    name="⏱️ Flight Time",
                    value=f"{int(hours):02d}:{int(minutes):02d}",
                    inline=True
                )
            
            await ctx.send(embed=embed)
        else:
            await ctx.send("❌ Error formatting flight information.")
    
    @flight_group.command(name='track')
    @commands.cooldown(1, 30, commands.BucketType.user)
    async def track_flight(self, ctx, callsign: str):
        """Track a specific flight with live updates."""
        log_command_usage(ctx, f'flight track {callsign}')
        
        callsign = callsign.upper()
        flight = self.active_flights.get(callsign)
        
        if not flight:
            embed = discord.Embed(
                title="❌ Flight Not Found",
                description=f"No active flight found with callsign `{callsign}`",
                color=self.config.ERROR_COLOR
            )
            await ctx.send(embed=embed)
            return
        
        # Create tracking embed
        embed = format_flightplan_embed(flight)
        if not embed:
            await ctx.send("❌ Error creating flight tracker.")
            return
        
        embed.title = f"📡 Tracking {callsign}"
        embed.add_field(
            name="ℹ️ Note",
            value="This message will auto-update with flight progress.",
            inline=False
        )
        
        message = await ctx.send(embed=embed)
        
        # Store tracking info (you could implement a more sophisticated tracking system)
        # For now, just send the current info
    
    @flight_group.command(name='history')
    @commands.cooldown(1, 15, commands.BucketType.channel)
    async def flight_history(self, ctx, limit: int = 10):
        """Show recent flight history."""
        log_command_usage(ctx, f'flight history {limit}')
        
        if not self.flight_history:
            embed = discord.Embed(
                title="📜 Flight History",
                description="No flight history available.",
                color=self.config.WARNING_COLOR
            )
            await ctx.send(embed=embed)
            return
        
        limit = min(max(limit, 1), 20)  # Limit between 1-20
        recent_flights = self.flight_history[-limit:]
        
        embed = discord.Embed(
            title=f"📜 Recent Flight History ({len(recent_flights)})",
            color=self.config.EMBED_COLOR,
            timestamp=datetime.utcnow()
        )
        
        for flight in reversed(recent_flights):
            callsign = flight.get('callsign', 'Unknown')
            departure = flight.get('departure', '???')
            arrival = flight.get('arrival', '???')
            pilot = flight.get('pilot', 'Unknown')
            completed_time = flight.get('completed_time')
            
            time_str = ""
            if completed_time:
                time_str = f"<t:{int(completed_time.timestamp())}:R>"
            
            embed.add_field(
                name=f"✈️ {callsign}",
                value=f"{departure} → {arrival}\n👨‍✈️ {pilot}\n⏰ {time_str}",
                inline=True
            )
        
        await ctx.send(embed=embed)
    
    @commands.command(name='airport', aliases=['apt'])
    @commands.cooldown(1, 10, commands.BucketType.user)
    async def airport_info(self, ctx, icao: str):
        """Get airport information and status."""
        log_command_usage(ctx, f'airport {icao}')
        
        icao = icao.upper()
        
        # Create mock airport data (in real implementation, this would come from API)
        airport_data = {
            'icao': icao,
            'name': f'{icao} International Airport',
            'weather': {
                'wind': 'Calm',
                'visibility': '10+ miles',
                'conditions': 'Clear'
            },
            'departures': len([f for f in self.active_flights.values() if f.get('departure') == icao]),
            'arrivals': len([f for f in self.active_flights.values() if f.get('arrival') == icao]),
            'runways': [
                {'number': '09L/27R', 'status': 'Open'},
                {'number': '09R/27L', 'status': 'Open'}
            ]
        }
        
        embed = format_airport_status(airport_data)
        await ctx.send(embed=embed)
    
    def update_flight_data(self, flight_data: Dict[str, Any]):
        """Update flight data from websocket."""
        try:
            callsign = flight_data.get('callsign')
            if not callsign:
                return
            
            # Rate limiting check
            now = datetime.utcnow()
            if (now - self.last_update_time).seconds < 60:
                self.update_count += 1
                if self.update_count > self.config.MAX_FLIGHTPLAN_UPDATES_PER_MINUTE:
                    return
            else:
                self.update_count = 0
                self.last_update_time = now
            
            # Add timestamp with timezone
            flight_data['last_update'] = now.replace(tzinfo=timezone.utc)
            
            # Check if flight already exists
            existing_flight = self.active_flights.get(callsign)
            
            if existing_flight:
                # Update existing flight
                existing_flight.update(flight_data)
                self.logger.debug(f"Updated existing flight: {callsign}")
            else:
                # New flight
                flight_data['filed_time'] = now.replace(tzinfo=timezone.utc)
                self.active_flights[callsign] = flight_data
                self.logger.info(f"New flight added: {callsign} - Total active flights: {len(self.active_flights)}")
            
            # Trigger dashboard update immediately
            self.logger.debug(f"Triggering dashboard update for {callsign}")
            self._trigger_dashboard_update()
            
            # Check if flight is completed
            status = flight_data.get('status', '').lower()
            if status in ['arrived', 'completed', 'cancelled']:
                self.complete_flight(callsign)
                # Trigger dashboard update for completed flight
                self._trigger_dashboard_update()
            
        except Exception as e:
            log_error_with_context(self.logger, e, "Error updating flight data")
    
    def complete_flight(self, callsign: str):
        """Move flight from active to history."""
        if callsign in self.active_flights:
            flight = self.active_flights.pop(callsign)
            flight['completed_time'] = datetime.utcnow().replace(tzinfo=timezone.utc)
            
            # Add to history
            self.flight_history.append(flight)
            
            # Keep only last 100 flights in history
            if len(self.flight_history) > 100:
                self.flight_history = self.flight_history[-100:]
            
            self.logger.info(f"Flight completed: {callsign}")
            # Trigger dashboard update for completed flight
            self._trigger_dashboard_update()
    

    def _trigger_dashboard_update(self):
        """Trigger dashboard update by calling the dashboard cog."""
        try:
            dashboard_cog = self.bot.get_cog('FlightDashboardCog')
            if dashboard_cog:
                # Schedule the update to run
                asyncio.create_task(dashboard_cog.update_all_dashboards())
                self.logger.debug("Dashboard update triggered")
            else:
                self.logger.warning("FlightDashboardCog not found for update")
        except Exception as e:
            self.logger.error(f"Failed to trigger dashboard update: {e}")

    @tasks.loop(minutes=5)
    async def cleanup_old_flights(self):
        """Clean up old inactive flights."""
        # Remove flights after 20 minutes of inactivity
        cutoff_time = datetime.utcnow().replace(tzinfo=timezone.utc) - timedelta(minutes=20)
        
        flights_to_remove = []
        for callsign, flight in self.active_flights.items():
            last_update = flight.get('last_update')
            if last_update and last_update < cutoff_time:
                flights_to_remove.append(callsign)
        
        for callsign in flights_to_remove:
            self.logger.info(f"Removing inactive flight after 20 minutes: {callsign}")
            self.complete_flight(callsign)
    
    @cleanup_old_flights.before_loop
    async def before_cleanup(self):
        """Wait for bot to be ready before starting cleanup."""
        await self.bot.wait_until_ready()

async def setup(bot):
    """Setup function for the cog."""
    await bot.add_cog(FlightplanCog(bot))
