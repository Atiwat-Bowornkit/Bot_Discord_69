import os
import discord
from discord.ext import commands
from keep_alive import keep_alive

# Define intents
# Note: To read message content for prefix commands, Message Content Intent must be enabled in Discord Developer Portal.
intents = discord.Intents.default()
intents.message_content = True

# Create bot instance
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f'Logged in as {bot.user.name} (ID: {bot.user.id})')
    print('------')
    # Sync slash commands to Discord globally
    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} slash command(s)")
    except Exception as e:
        print(f"Failed to sync slash commands: {e}")

# 1. Prefix Command: !ping
@bot.command(name="ping")
async def ping(ctx):
    latency = round(bot.latency * 1000)
    await ctx.send(f'Pong! 🏓 ({latency}ms)')

# 2. Slash Command: /ping
@bot.tree.command(name="ping", description="Check the bot's latency")
async def slash_ping(interaction: discord.Interaction):
    latency = round(bot.latency * 1000)
    await interaction.response.send_message(f'Pong! 🏓 ({latency}ms)')

# 3. Slash Command: /hello
@bot.tree.command(name="hello", description="Say hello to the bot")
async def slash_hello(interaction: discord.Interaction):
    await interaction.response.send_message(f'Hello {interaction.user.mention}! 👋')

if __name__ == "__main__":
    # Start the web server to keep the bot alive on Render
    keep_alive()
    
    # Run the bot with token from environment variable
    token = os.environ.get("DISCORD_TOKEN")
    if token:
        bot.run(token)
    else:
        print("Error: DISCORD_TOKEN environment variable is missing.")
