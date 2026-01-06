import discord
from discord.ext import commands
import logging
from dotenv import load_dotenv
import os
import requests

load_dotenv()
token = os.getenv('DISCORD_TOKEN')
FOOTBALL_API_KEY = os.getenv("FOOTBALL_API_KEY")

handler = logging.FileHandler(filename='discord.log', encoding='utf-8', mode='w')
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix='*', intents=intents)
secret_role = "test"

BASE_URL = "https://v3.football.api-sports.io"
HEADERS = {
    "x-apisports-key": FOOTBALL_API_KEY
}
PREMIER_LEAGUE_ID = 39
SEASON = 2024

def get_team_id(team_name):
    team_name = team_name.strip().lower()

    url = f"{BASE_URL}/teams"
    params = {
        "league": PREMIER_LEAGUE_ID,
        "season": SEASON
    }

    try:
        response = requests.get(url, headers=HEADERS, params=params)
        response.raise_for_status()
        data = response.json()
        
        print(f"API Response Status: {response.status_code}")
        print(f"Looking for team: {team_name}")
        
        if not data.get("response"):
            print("No teams in response")
            return None
        
        print("Available teams:")
        for entry in data["response"]:
            api_name = entry["team"]["name"]
            print(f"  - {api_name} (ID: {entry['team']['id']})")

        for entry in data["response"]:
            api_name = entry["team"]["name"].lower()

            if team_name == api_name or team_name in api_name:
                print(f"Match found: {entry['team']['name']} (ID: {entry['team']['id']})")
                return entry["team"]["id"]

        print(f"No match found for '{team_name}'")
        return None
        
    except Exception as e:
        print(f"Error in get_team_id: {e}")
        return None

@bot.command()
async def score(ctx, *, team_name):
    """Get the latest match score for a team"""
    await ctx.send(f"Looking up {team_name}...")
    
    team_id = get_team_id(team_name)

    if not team_id:
        await ctx.send(f"❌ Team not found. Make sure you spelled it correctly!\n"
                      f"Try: Arsenal, Chelsea, Liverpool, Manchester United, etc.")
        return

    print(f"Found team ID: {team_id}, fetching fixtures...")

    url = f"{BASE_URL}/fixtures"
    params = {
        "league": PREMIER_LEAGUE_ID,
        "season": SEASON,
        "team": team_id
    }

    try:
        response = requests.get(url, headers=HEADERS, params=params)
        response.raise_for_status()
        data = response.json()
        
        print(f"Fixtures API Response: {response.status_code}")
        
        if not data.get("response") or len(data["response"]) == 0:
            await ctx.send("No matches found for that team this season.")
            return

        finished_matches = [m for m in data["response"] if m["fixture"]["status"]["short"] == "FT"]
        
        if not finished_matches:
            await ctx.send("No completed matches found yet this season.")
            return
        
        finished_matches.sort(key=lambda x: x["fixture"]["date"], reverse=True)
        match = finished_matches[0]
        
        home = match["teams"]["home"]["name"]
        away = match["teams"]["away"]["name"]
        goals = match["goals"]
        status = match["fixture"]["status"]["short"]

        embed = discord.Embed(
            title="Latest Match (Full Time)",
            description=f"**{home} {goals['home']} - {goals['away']} {away}**",
            color=discord.Color.blue()
        )
        
        match_date = match["fixture"]["date"][:10]
        embed.add_field(name="Date", value=match_date, inline=True)
        
        await ctx.send(embed=embed)
        
    except Exception as e:
        print(f"Error fetching fixtures: {e}")
        await ctx.send(f"Error fetching match data: {str(e)}")

@bot.command()
async def fixtures(ctx, *, team_name):
    """Get upcoming fixtures for a team"""
    team_id = get_team_id(team_name)
    if not team_id:
        await ctx.send("Team not found.")
        return

    url = f"{BASE_URL}/fixtures"
    params = {
        "league": PREMIER_LEAGUE_ID,
        "season": SEASON,
        "team": team_id
    }

    try:
        response = requests.get(url, headers=HEADERS, params=params)
        response.raise_for_status()
        data = response.json()

        if not data.get("response") or len(data["response"]) == 0:
            await ctx.send("No fixtures found.")
            return

        from datetime import datetime
        now = datetime.utcnow()
        
        upcoming = [m for m in data["response"] 
                   if m["fixture"]["status"]["short"] in ["NS", "TBD"]]
        
        # Sort by date (soonest first)
        upcoming.sort(key=lambda x: x["fixture"]["date"])
        
        if not upcoming:
            await ctx.send("No upcoming fixtures found.")
            return
        
        # Take only first 5
        upcoming = upcoming[:5]

        embed = discord.Embed(
            title=f"Upcoming Fixtures – {team_name.title()}",
            color=discord.Color.green()
        )

        for match in upcoming:
            home = match["teams"]["home"]["name"]
            away = match["teams"]["away"]["name"]
            date = match["fixture"]["date"][:10]
            embed.add_field(name=date, value=f"{home} vs {away}", inline=False)

        await ctx.send(embed=embed)
        
    except Exception as e:
        print(f"Error fetching fixtures: {e}")
        await ctx.send(f"Error fetching fixtures: {str(e)}")

@bot.command()
async def table(ctx):
    """Show the Premier League table"""
    url = f"{BASE_URL}/standings"
    params = {
        "league": PREMIER_LEAGUE_ID,
        "season": SEASON
    }

    try:
        response = requests.get(url, headers=HEADERS, params=params)
        response.raise_for_status()
        data = response.json()
        
        standings = data["response"][0]["league"]["standings"][0]

        embed = discord.Embed(
            title="Premier League Table",
            color=discord.Color.gold()
        )

        for team in standings[:10]:
            embed.add_field(
                name=f"{team['rank']}. {team['team']['name']}",
                value=f"{team['points']} pts",
                inline=False
            )

        await ctx.send(embed=embed)
        
    except Exception as e:
        print(f"Error fetching table: {e}")
        await ctx.send(f"Error fetching table: {str(e)}")

@bot.event
async def on_ready():
    print(f"We are ready to go in, {bot.user.name}")

@bot.event
async def on_member_join(member):
    await member.send(f"Welcome to the server {member.name}")

@bot.event
async def on_message(message):
    if message.author == bot.user:
        return
    
    if "shit" in message.content.lower():
        await message.delete()
        await message.channel.send(f"{message.author.mention} - dont use that word!")

    await bot.process_commands(message)

@bot.command()
async def hello(ctx):
    await ctx.send(f"Hello {ctx.author.mention}!")

@bot.command()
async def assign(ctx):
    role = discord.utils.get(ctx.guild.roles, name=secret_role)
    if role:
        await ctx.author.add_roles(role)
        await ctx.send(f"{ctx.author.mention} is now assigned to {secret_role}")
    else:
        await ctx.send("Role doesnt exist!")

@bot.command()
async def remove(ctx):
    role = discord.utils.get(ctx.guild.roles, name=secret_role)
    if role:
        await ctx.author.remove_roles(role)
        await ctx.send(f"{ctx.author.mention} has had the {secret_role} removed")
    else:
        await ctx.send("Role doesnt exist!")

@bot.command()
async def dm(ctx, *, msg):
    await ctx.author.send(f"You said {msg}")

@bot.command()
async def reply(ctx):
    await ctx.reply("This is a reply to your message")

@bot.command()
async def poll(ctx, *, question):
    embed = discord.Embed(title="New Poll", description=question)
    poll_message = await ctx.send(embed=embed)
    await poll_message.add_reaction("👍")
    await poll_message.add_reaction("👎")

@bot.command()
@commands.has_role(secret_role)
async def secret(ctx):
    await ctx.send("Welcome to the club!")

@secret.error
async def secret_error(ctx, error):
    if isinstance(error, commands.MissingRole):
        await ctx.send("You do not have permission to do that!")

bot.run(token, log_handler=handler, log_level=logging.DEBUG)