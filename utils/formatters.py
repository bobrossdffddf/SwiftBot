"""
Data formatting utilities for PTFS ATC24 Discord Bot.
"""

import discord
from datetime import datetime
from typing import Optional, Dict, Any

def format_flightplan_embed(data: Dict[str, Any]) -> Optional[discord.Embed]:
    """Format flightplan data into a Discord embed.
    
    Args:
        data: Flightplan data dictionary
    
    Returns:
        Discord embed or None if data is invalid
    """
    try:
        # Extract flightplan information (handle both old and new data formats)
        callsign = data.get('callsign', 'Unknown')
        aircraft = data.get('aircraft', data.get('aircraftType', 'Unknown'))
        
        # Handle departure/arrival (new format uses 'departing'/'arriving')
        departure = data.get('departing', data.get('departure', 'Unknown'))
        arrival = data.get('arriving', data.get('arrival', 'Unknown'))
        
        # Handle flight plan specific fields
        flightrules = data.get('flightrules', 'Unknown')
        flightlevel = data.get('flightlevel', 'Unknown')
        route = data.get('route', 'N/A')
        pilot = data.get('pilot', data.get('robloxName', 'Unknown'))
        
        # Handle status (flight plans are "Filed" by default)
        if data.get('type') == 'flightplan':
            status = 'Filed'
            color = 0x00ff00  # Green for filed flight plans
        else:
            status = data.get('status', 'Unknown')
            color = get_status_color(status)
        
        # Create embed
        embed = discord.Embed(
            title=f"📋 Flight Plan: {callsign}",
            color=color,
            timestamp=datetime.utcnow()
        )
        
        # Add basic flight info
        embed.add_field(
            name="🛫 Route",
            value=f"{departure} → {arrival}",
            inline=True
        )
        
        embed.add_field(
            name="✈️ Aircraft",
            value=aircraft,
            inline=True
        )
        
        embed.add_field(
            name="📊 Flight Rules",
            value=flightrules,
            inline=True
        )
        
        # Add route information
        embed.add_field(
            name="🗺️ Route",
            value=route if route != 'N/A' and len(route) <= 50 else (route[:47] + "..." if route != 'N/A' else "Direct"),
            inline=False
        )
        
        # Add flight level and pilot info
        embed.add_field(
            name="📈 Flight Level",
            value=f"FL{flightlevel}" if flightlevel != 'Unknown' else 'Unknown',
            inline=True
        )
        
        embed.add_field(
            name="👨‍✈️ Pilot",
            value=pilot,
            inline=True
        )
        
        embed.add_field(
            name="📊 Status",
            value=format_status(status),
            inline=True
        )
        
        # Add timestamp
        embed.add_field(
            name="⏰ Filed",
            value="<t:" + str(int(datetime.utcnow().timestamp())) + ":R>",
            inline=False
        )
        
        # Set footer
        embed.set_footer(text="PTFS ATC24 • Flight Plan System")
        
        return embed
        
    except Exception as e:
        # Log error and return None
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error formatting flightplan embed: {e}")
        return None

def get_status_color(status: str) -> int:
    """Get Discord embed color based on flight status.
    
    Args:
        status: Flight status string
    
    Returns:
        Integer color value
    """
    status = status.lower()
    
    if status in ['boarding', 'preparing']:
        return 0xffaa00  # Orange
    elif status in ['taxiing', 'takeoff', 'departing']:
        return 0x00aaff  # Blue
    elif status in ['enroute', 'cruising', 'climbing', 'descending']:
        return 0x00ff00  # Green
    elif status in ['approach', 'landing', 'arrived']:
        return 0xaa00ff  # Purple
    elif status in ['cancelled', 'delayed', 'emergency']:
        return 0xff0000  # Red
    else:
        return 0x888888  # Gray

def format_status(status: str) -> str:
    """Format flight status with emoji.
    
    Args:
        status: Flight status string
    
    Returns:
        Formatted status string with emoji
    """
    status_lower = status.lower()
    
    status_emojis = {
        'filed': '📋 Filed',
        'boarding': '🚪 Boarding',
        'preparing': '⚙️ Preparing',
        'taxiing': '🚕 Taxiing',
        'takeoff': '🛫 Takeoff',
        'departing': '⬆️ Departing',
        'enroute': '✈️ En Route',
        'cruising': '➡️ Cruising',
        'climbing': '📈 Climbing',
        'descending': '📉 Descending',
        'approach': '🎯 Approach',
        'landing': '🛬 Landing',
        'arrived': '✅ Arrived',
        'cancelled': '❌ Cancelled',
        'delayed': '⏰ Delayed',
        'emergency': '🚨 Emergency'
    }
    
    return status_emojis.get(status_lower, f"❓ {status.title()}")

def format_airline_stats(stats: Dict[str, Any]) -> discord.Embed:
    """Format airline statistics into a Discord embed.
    
    Args:
        stats: Airline statistics data
    
    Returns:
        Discord embed with airline stats
    """
    embed = discord.Embed(
        title="📊 PTFS ATC24 Airline Statistics",
        color=0x00ff00,
        timestamp=datetime.utcnow()
    )
    
    # Add basic stats
    total_flights = stats.get('total_flights', 0)
    active_flights = stats.get('active_flights', 0)
    total_pilots = stats.get('total_pilots', 0)
    online_pilots = stats.get('online_pilots', 0)
    
    embed.add_field(
        name="✈️ Flights",
        value=f"Active: {active_flights}\nTotal: {total_flights:,}",
        inline=True
    )
    
    embed.add_field(
        name="👨‍✈️ Pilots",
        value=f"Online: {online_pilots}\nTotal: {total_pilots:,}",
        inline=True
    )
    
    # Add top airlines if available
    top_airlines = stats.get('top_airlines', [])
    if top_airlines:
        airline_text = ""
        for i, airline in enumerate(top_airlines[:5], 1):
            name = airline.get('name', 'Unknown')
            flights = airline.get('flights', 0)
            airline_text += f"{i}. {name} ({flights} flights)\n"
        
        embed.add_field(
            name="🏆 Top Airlines",
            value=airline_text,
            inline=False
        )
    
    embed.set_footer(text="PTFS ATC24 • Statistics")
    return embed

def format_airport_status(airport_data: Dict[str, Any]) -> discord.Embed:
    """Format airport status into a Discord embed.
    
    Args:
        airport_data: Airport status data
    
    Returns:
        Discord embed with airport status
    """
    icao = airport_data.get('icao', 'Unknown')
    name = airport_data.get('name', 'Unknown Airport')
    
    embed = discord.Embed(
        title=f"🛬 {icao} - {name}",
        color=0x00aaff,
        timestamp=datetime.utcnow()
    )
    
    # Add weather info if available
    weather = airport_data.get('weather', {})
    if weather:
        wind = weather.get('wind', 'Calm')
        visibility = weather.get('visibility', 'Unknown')
        conditions = weather.get('conditions', 'Clear')
        
        embed.add_field(
            name="🌤️ Weather",
            value=f"Wind: {wind}\nVisibility: {visibility}\nConditions: {conditions}",
            inline=True
        )
    
    # Add traffic info
    departures = airport_data.get('departures', 0)
    arrivals = airport_data.get('arrivals', 0)
    
    embed.add_field(
        name="📊 Traffic",
        value=f"Departures: {departures}\nArrivals: {arrivals}",
        inline=True
    )
    
    # Add runway status
    runways = airport_data.get('runways', [])
    if runways:
        runway_text = ""
        for runway in runways:
            number = runway.get('number', '??')
            status = runway.get('status', 'Unknown')
            runway_text += f"RWY {number}: {status}\n"
        
        embed.add_field(
            name="🛫 Runways",
            value=runway_text,
            inline=False
        )
    
    embed.set_footer(text="PTFS ATC24 • Airport Status")
    return embed
