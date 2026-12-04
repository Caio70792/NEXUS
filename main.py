import asyncio
import discord
from discord.ext import commands
from nexus import config

intents = discord.Intents.default()
intents.guilds = True
intents.members = True  # Ative Server Members Intent no Developer Portal.

bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"NEXUS conectado como {bot.user} (ID: {bot.user.id})")
    try:
        synced = await bot.tree.sync()
        print(f"{len(synced)} comandos slash sincronizados.")
    except Exception as exc:
        print(f"Falha ao sincronizar comandos: {exc}")

async def main():
    if not config.TOKEN or config.TOKEN == "COLE_SEU_TOKEN_AQUI":
        raise SystemExit("Configure DISCORD_TOKEN no arquivo .env antes de iniciar.")
    async with bot:
        await bot.load_extension("nexus.cogs.ai_chat")
        await bot.load_extension("nexus.cogs.server_builder")
        await bot.start(config.TOKEN)

if __name__ == "__main__":
    asyncio.run(main())
