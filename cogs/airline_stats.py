"""
Airline statistics cog for PTFS ATC24 Discord Bot.
"""

import discord
from discord.ext import commands, tasks
from datetime import datetime, timedelta
from collections import defaultdict, Counter
from typing import Dict, List, Any
import json

from utils.formatters import format_airline_stats
from utils.logger import log_command_usage, log_error_with_context

class AirlineStatsCog(commands.Cog):
    """Cog for airline statistics and leaderboards."""
    
    def __init__(self, bot):
        """Initialize the airline stats cog."""
        self.bot = bot
        self.logger = self.bot.logger
        self.config = bot.config
        
        # Statistics storage
        self.airline_stats = defaultdict(lambda: {
            'flights': 0,
            'total_distance': 0,
            'total_time': 0,
            'pilots': set(),
            'routes': Counter(),
            'aircraft': Counter()
        })
        
        self.pilot_stats = defaultdict(lambda: {
            'flights': 0,
            'total_distance': 0,
            'total_time': 0,
            'airlines': set(),
            'routes': Counter(),
            'aircraft': Counter()
        })
        
        # Daily/weekly statistics
        self.daily_stats = defaultdict(lambda: {'flights': 0, 'distance': 0})
        self.weekly_stats = defaultdict(lambda: {'flights': 0, 'distance': 0})
        
        # Start statistics update task
        if self.config.ENABLE_AIRLINE_STATS:
            self.update_statistics.start()
    
    def cog_unload(self):
        """Clean up when cog is unloaded."""
        if self.update_statistics.is_running():
            self.update_statistics.cancel()
    
    @commands.group(name='stats', aliases=['statistics'])
    async def stats_group(self, ctx):
        """Statistics commands."""
        if ctx.invoked_subcommand is None:
            embed = discord.Embed(
                title="📊 Statistics Commands",
                description="Available statistics commands",
                color=self.config.EMBED_COLOR
            )
            
            embed.add_field(
                name=f"`{self.config.COMMAND_PREFIX}stats airlines`",
                value="Show airline leaderboard",
                inline=False
            )
            
            embed.add_field(
                name=f"`{self.config.COMMAND_PREFIX}stats pilots`",
                value="Show pilot leaderboard",
                inline=False
            )
            
            embed.add_field(
                name=f"`{self.config.COMMAND_PREFIX}stats airline <name>`",
                value="Show detailed airline statistics",
                inline=False
            )
            
            embed.add_field(
                name=f"`{self.config.COMMAND_PREFIX}stats pilot <name>`",
                value="Show detailed pilot statistics",
                inline=False
            )
            
            embed.add_field(
                name=f"`{self.config.COMMAND_PREFIX}stats server`",
                value="Show overall server statistics",
                inline=False
            )
            
            await ctx.send(embed=embed)
    
    @stats_group.command(name='airlines', aliases=['airline'])
    @commands.cooldown(1, 30, commands.BucketType.channel)
    async def airline_leaderboard(self, ctx, sort_by: str = "flights"):
        """Show airline leaderboard."""
        log_command_usage(ctx, f'stats airlines {sort_by}')
        
        if not self.airline_stats:
            embed = discord.Embed(
                title="📊 Airline Statistics",
                description="No airline data available yet.",
                color=self.config.WARNING_COLOR
            )
            await ctx.send(embed=embed)
            return
        
        # Sort airlines
        sort_key = sort_by.lower()
        if sort_key == "distance":
            sorted_airlines = sorted(
                self.airline_stats.items(),
                key=lambda x: x[1]['total_distance'],
                reverse=True
            )
        elif sort_key == "time":
            sorted_airlines = sorted(
                self.airline_stats.items(),
                key=lambda x: x[1]['total_time'],
                reverse=True
            )
        else:  # Default to flights
            sorted_airlines = sorted(
                self.airline_stats.items(),
                key=lambda x: x[1]['flights'],
                reverse=True
            )
        
        embed = discord.Embed(
            title=f"🏆 Airline Leaderboard (by {sort_key})",
            color=self.config.EMBED_COLOR,
            timestamp=datetime.utcnow()
        )
        
        # Show top 10 airlines
        for i, (airline, stats) in enumerate(sorted_airlines[:10], 1):
            flights = stats['flights']
            distance = stats['total_distance']
            pilots = len(stats['pilots'])
            
            if sort_key == "distance":
                value = f"Distance: {distance:,} nm"
            elif sort_key == "time":
                hours = stats['total_time'] // 3600
                value = f"Time: {hours:,} hours"
            else:
                value = f"Flights: {flights:,}"
            
            embed.add_field(
                name=f"{i}. {airline}",
                value=f"{value}\n👨‍✈️ {pilots} pilots",
                inline=True
            )
        
        embed.set_footer(text="PTFS ATC24 • Airline Statistics")
        await ctx.send(embed=embed)
    
    @stats_group.command(name='pilots', aliases=['pilot'])
    @commands.cooldown(1, 30, commands.BucketType.channel)
    async def pilot_leaderboard(self, ctx, sort_by: str = "flights"):
        """Show pilot leaderboard."""
        log_command_usage(ctx, f'stats pilots {sort_by}')
        
        if not self.pilot_stats:
            embed = discord.Embed(
                title="📊 Pilot Statistics",
                description="No pilot data available yet.",
                color=self.config.WARNING_COLOR
            )
            await ctx.send(embed=embed)
            return
        
        # Sort pilots
        sort_key = sort_by.lower()
        if sort_key == "distance":
            sorted_pilots = sorted(
                self.pilot_stats.items(),
                key=lambda x: x[1]['total_distance'],
                reverse=True
            )
        elif sort_key == "time":
            sorted_pilots = sorted(
                self.pilot_stats.items(),
                key=lambda x: x[1]['total_time'],
                reverse=True
            )
        else:  # Default to flights
            sorted_pilots = sorted(
                self.pilot_stats.items(),
                key=lambda x: x[1]['flights'],
                reverse=True
            )
        
        embed = discord.Embed(
            title=f"🏆 Pilot Leaderboard (by {sort_key})",
            color=self.config.EMBED_COLOR,
            timestamp=datetime.utcnow()
        )
        
        # Show top 15 pilots
        for i, (pilot, stats) in enumerate(sorted_pilots[:15], 1):
            flights = stats['flights']
            distance = stats['total_distance']
            airlines = len(stats['airlines'])
            
            if sort_key == "distance":
                value = f"Distance: {distance:,} nm"
            elif sort_key == "time":
                hours = stats['total_time'] // 3600
                value = f"Time: {hours:,} hours"
            else:
                value = f"Flights: {flights:,}"
            
            embed.add_field(
                name=f"{i}. {pilot}",
                value=f"{value}\n🏢 {airlines} airlines",
                inline=True
            )
        
        embed.set_footer(text="PTFS ATC24 • Pilot Statistics")
        await ctx.send(embed=embed)
    
    @stats_group.command(name='server', aliases=['overall'])
    @commands.cooldown(1, 60, commands.BucketType.guild)
    async def server_stats(self, ctx):
        """Show overall server statistics."""
        log_command_usage(ctx, 'stats server')
        
        # Calculate totals
        total_flights = sum(stats['flights'] for stats in self.airline_stats.values())
        total_distance = sum(stats['total_distance'] for stats in self.airline_stats.values())
        total_time = sum(stats['total_time'] for stats in self.airline_stats.values())
        total_airlines = len(self.airline_stats)
        total_pilots = len(self.pilot_stats)
        
        # Get active flights from flightplan cog
        active_flights = 0
        flightplan_cog = self.bot.get_cog('FlightplanCog')
        if flightplan_cog:
            active_flights = len(flightplan_cog.active_flights)
        
        # Get most popular routes and aircraft
        all_routes = Counter()
        all_aircraft = Counter()
        
        for stats in self.airline_stats.values():
            all_routes.update(stats['routes'])
            all_aircraft.update(stats['aircraft'])
        
        embed = discord.Embed(
            title="🌍 PTFS ATC24 Server Statistics",
            color=self.config.EMBED_COLOR,
            timestamp=datetime.utcnow()
        )
        
        embed.add_field(
            name="📊 Overall Stats",
            value=f"Total Flights: {total_flights:,}\nActive Flights: {active_flights:,}\nTotal Distance: {total_distance:,} nm\nTotal Time: {total_time // 3600:,} hours",
            inline=True
        )
        
        embed.add_field(
            name="👥 Community",
            value=f"Airlines: {total_airlines:,}\nPilots: {total_pilots:,}",
            inline=True
        )
        
        # Add popular routes
        if all_routes:
            top_routes = all_routes.most_common(5)
            route_text = "\n".join([f"{i+1}. {route} ({count})" for i, (route, count) in enumerate(top_routes)])
            embed.add_field(
                name="🗺️ Popular Routes",
                value=route_text,
                inline=False
            )
        
        # Add popular aircraft
        if all_aircraft:
            top_aircraft = all_aircraft.most_common(5)
            aircraft_text = "\n".join([f"{i+1}. {aircraft} ({count})" for i, (aircraft, count) in enumerate(top_aircraft)])
            embed.add_field(
                name="✈️ Popular Aircraft",
                value=aircraft_text,
                inline=False
            )
        
        # Add daily stats
        today = datetime.utcnow().date()
        today_stats = self.daily_stats.get(str(today), {'flights': 0, 'distance': 0})
        
        embed.add_field(
            name="📅 Today's Activity",
            value=f"Flights: {today_stats['flights']:,}\nDistance: {today_stats['distance']:,} nm",
            inline=True
        )
        
        embed.set_footer(text="PTFS ATC24 • Server Statistics")
        await ctx.send(embed=embed)
    
    def update_flight_statistics(self, flight_data: Dict[str, Any]):
        """Update statistics when a flight is completed."""
        try:
            # Extract flight information
            airline = flight_data.get('airline', 'Independent')
            pilot = flight_data.get('pilot', 'Unknown')
            departure = flight_data.get('departure', 'Unknown')
            arrival = flight_data.get('arrival', 'Unknown')
            aircraft = flight_data.get('aircraft', 'Unknown')
            distance = flight_data.get('distance', 0)
            flight_time = flight_data.get('flight_time', 0)
            
            route = f"{departure}-{arrival}"
            
            # Update airline statistics
            airline_stats = self.airline_stats[airline]
            airline_stats['flights'] += 1
            airline_stats['total_distance'] += distance
            airline_stats['total_time'] += flight_time
            airline_stats['pilots'].add(pilot)
            airline_stats['routes'][route] += 1
            airline_stats['aircraft'][aircraft] += 1
            
            # Update pilot statistics
            pilot_stats = self.pilot_stats[pilot]
            pilot_stats['flights'] += 1
            pilot_stats['total_distance'] += distance
            pilot_stats['total_time'] += flight_time
            pilot_stats['airlines'].add(airline)
            pilot_stats['routes'][route] += 1
            pilot_stats['aircraft'][aircraft] += 1
            
            # Update daily statistics
            today = str(datetime.utcnow().date())
            self.daily_stats[today]['flights'] += 1
            self.daily_stats[today]['distance'] += distance
            
            # Update weekly statistics
            week = datetime.utcnow().strftime("%Y-W%U")
            self.weekly_stats[week]['flights'] += 1
            self.weekly_stats[week]['distance'] += distance
            
            self.logger.debug(f"Updated statistics for flight: {flight_data.get('callsign', 'Unknown')}")
            
        except Exception as e:
            log_error_with_context(self.logger, e, "Error updating flight statistics")
    
    @tasks.loop(hours=1)
    async def update_statistics(self):
        """Periodic statistics update and cleanup."""
        try:
            # Clean up old daily stats (keep last 30 days)
            cutoff_date = datetime.utcnow().date() - timedelta(days=30)
            dates_to_remove = []
            
            for date_str in self.daily_stats.keys():
                try:
                    date_obj = datetime.strptime(date_str, "%Y-%m-%d").date()
                    if date_obj < cutoff_date:
                        dates_to_remove.append(date_str)
                except ValueError:
                    continue
            
            for date_str in dates_to_remove:
                del self.daily_stats[date_str]
            
            # Clean up old weekly stats (keep last 12 weeks)
            cutoff_week = datetime.utcnow() - timedelta(weeks=12)
            weeks_to_remove = []
            
            for week_str in self.weekly_stats.keys():
                try:
                    year, week = week_str.split('-W')
                    week_date = datetime.strptime(f"{year}-W{week}-1", "%Y-W%U-%w")
                    if week_date < cutoff_week:
                        weeks_to_remove.append(week_str)
                except (ValueError, IndexError):
                    continue
            
            for week_str in weeks_to_remove:
                del self.weekly_stats[week_str]
            
            self.logger.debug("Statistics cleanup completed")
            
        except Exception as e:
            log_error_with_context(self.logger, e, "Error during statistics update")
    
    @update_statistics.before_loop
    async def before_statistics_update(self):
        """Wait for bot to be ready before starting statistics update."""
        await self.bot.wait_until_ready()

async def setup(bot):
    """Setup function for the cog."""
    if bot.config.ENABLE_AIRLINE_STATS:
        await bot.add_cog(AirlineStatsCog(bot))
