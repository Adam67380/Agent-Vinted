import sys
import os
import discord
from discord.ext import commands

# Ajouter le dossier parent au path pour importer lbc
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lbc-main'))

from config import DISCORD_TOKEN

bot = commands.Bot(command_prefix="!", intents=discord.Intents.default())


@bot.event
async def on_ready():
    print(f"Bot connecté en tant que {bot.user}")
    await bot.load_extension("cogs.search")
    await bot.load_extension("cogs.alerts")
    await bot.load_extension("cogs.stats")
    await bot.load_extension("cogs.favorites")
    try:
        synced = await bot.tree.sync()
        print(f"{len(synced)} commande(s) synchronisée(s)")
    except Exception as e:
        print(f"Erreur de sync: {e}")


if __name__ == "__main__":
    if not DISCORD_TOKEN:
        print("Erreur: DISCORD_TOKEN non défini. Copie .env.example en .env et ajoute ton token.")
        sys.exit(1)
    bot.run(DISCORD_TOKEN)
