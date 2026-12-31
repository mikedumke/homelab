import discord
from discord import app_commands
import os
from ride_or_play import build_message, format_forecasts, random_games, FORECAST_DAYS, NUMBER_OF_GAMES
import asyncio

intents = discord.Intents.default()

client = discord.Client(intents=intents)
tree = app_commands.CommandTree(client)

@client.event
async def on_ready():
    synced = await tree.sync()
    print(f'Logged in as {client.user}')
    print(f'There was {len(synced)} command(s) synced.')

@tree.command(name="hello", description="Say hello to the bot")
async def hello(interaction):
    await interaction.response.send_message("Hello!")

@tree.command(name="wassup", description="Say wassup to the bot")
async def wassup(interaction):
    await interaction.response.send_message("Wassup!")

@tree.command(name="rideorplay", description="Are we hitting the slopes or playing a game today?")
async def rideorplay(interaction):
    await interaction.response.defer()
    message = await asyncio.to_thread(build_message)
    await interaction.followup.send(message)

@tree.command(name="forecasts", description="Get the snow forecasts for all mountains")
@app_commands.describe(number_of_days="How many days out would you like to see (1-7)?")
async def forecasts(interaction, number_of_days: app_commands.Range[int, 1, 7] = FORECAST_DAYS):
    await interaction.response.defer()
    message = await asyncio.to_thread(format_forecasts, number_of_days)
    await interaction.followup.send(message)

@tree.command(name="randomgame", description="Get a set of random games to play")
@app_commands.describe(number_of_games="How many random games do you want listed (1-25)?")
async def randomgames(interaction, number_of_games: app_commands.Range[int, 1, 25] = NUMBER_OF_GAMES):
    await interaction.response.defer()
    message = await asyncio.to_thread(random_games, number_of_games)
    await interaction.followup.send(message)

client.run(os.getenv('BOT_TOKEN'))

