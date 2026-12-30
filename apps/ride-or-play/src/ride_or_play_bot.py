import discord
from discord import app_commands
import os
from ride_or_play import build_message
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

client.run(os.getenv('BOT_TOKEN'))

