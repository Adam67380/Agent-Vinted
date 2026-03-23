import json
import os
import time

import discord
from discord import app_commands
from discord.ext import commands, tasks

import lbc

from config import ALERT_CHANNEL_ID
from cogs.search import build_ad_embed

FAVORITES_FILE = os.path.join(os.path.dirname(__file__), '..', 'favorites.json')

# Vérifier les favoris toutes les 10 minutes
FAV_CHECK_INTERVAL = 600


def load_favorites() -> list[dict]:
    if os.path.exists(FAVORITES_FILE):
        with open(FAVORITES_FILE, 'r') as f:
            return json.load(f)
    return []


def save_favorites(favorites: list[dict]):
    with open(FAVORITES_FILE, 'w') as f:
        json.dump(favorites, f, indent=2, ensure_ascii=False)


class FavoritesCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.client = lbc.Client(request_verify=False)
        self.favorites = load_favorites()
        self.price_checker.start()

    def cog_unload(self):
        self.price_checker.cancel()

    @tasks.loop(seconds=FAV_CHECK_INTERVAL)
    async def price_checker(self):
        """Vérifie les baisses de prix sur les annonces suivies."""
        if not self.favorites:
            return

        channel = self.bot.get_channel(ALERT_CHANNEL_ID)
        if not channel:
            return

        updated = False
        for fav in self.favorites:
            try:
                ad = self.client.get_ad(fav["ad_id"])
                if ad and ad.price is not None:
                    old_price = fav.get("last_price")
                    if old_price is not None and ad.price < old_price:
                        drop = old_price - ad.price
                        pct = (drop / old_price) * 100

                        embed = discord.Embed(
                            title=f"Baisse de prix : {ad.subject[:200]}",
                            url=ad.url,
                            color=0x00FF00,
                        )
                        embed.add_field(name="Ancien prix", value=f"~~{old_price:.0f} €~~", inline=True)
                        embed.add_field(name="Nouveau prix", value=f"**{ad.price:.0f} €**", inline=True)
                        embed.add_field(name="Économie", value=f"-{drop:.0f} € (-{pct:.0f}%)", inline=True)

                        location_str = ad.location.city_label or ad.location.department_name or "N/A"
                        embed.add_field(name="Localisation", value=location_str, inline=True)

                        if ad.images and len(ad.images) > 0:
                            embed.set_thumbnail(url=ad.images[0])

                        user_mention = f"<@{fav['user_id']}>"
                        await channel.send(content=f"**Baisse de prix !** {user_mention}", embed=embed)

                    fav["last_price"] = ad.price
                    fav["last_check"] = int(time.time())
                    updated = True
            except Exception as e:
                print(f"Erreur check favori {fav.get('ad_id')}: {e}")

        if updated:
            save_favorites(self.favorites)

    @price_checker.before_loop
    async def before_price_checker(self):
        await self.bot.wait_until_ready()

    # --- Commandes ---

    fav_group = app_commands.Group(name="fav", description="Suivre des annonces et détecter les baisses de prix")

    @fav_group.command(name="add", description="Suivre une annonce pour détecter les baisses de prix")
    @app_commands.describe(
        url="Lien de l'annonce Leboncoin (ex: https://www.leboncoin.fr/...)",
    )
    async def fav_add(self, interaction: discord.Interaction, url: str):
        # Extraire l'ID de l'annonce depuis l'URL
        ad_id = None
        try:
            parts = url.rstrip("/").split("/")
            for part in reversed(parts):
                if part.isdigit():
                    ad_id = int(part)
                    break
        except Exception:
            pass

        if not ad_id:
            await interaction.response.send_message("URL invalide. Colle le lien complet d'une annonce Leboncoin.")
            return

        # Vérifier si déjà suivi
        existing = [f for f in self.favorites if f["ad_id"] == ad_id and f["user_id"] == interaction.user.id]
        if existing:
            await interaction.response.send_message("Tu suis déjà cette annonce.")
            return

        await interaction.response.defer()

        try:
            ad = self.client.get_ad(ad_id)
        except Exception as e:
            await interaction.followup.send(f"Impossible de récupérer l'annonce: {e}")
            return

        fav = {
            "ad_id": ad_id,
            "user_id": interaction.user.id,
            "title": ad.subject,
            "url": ad.url or url,
            "initial_price": ad.price,
            "last_price": ad.price,
            "last_check": int(time.time()),
            "created_at": int(time.time()),
        }

        self.favorites.append(fav)
        save_favorites(self.favorites)

        embed = discord.Embed(
            title="Annonce suivie",
            description=f"[{ad.subject[:200]}]({ad.url})",
            color=0x2ECC71,
        )
        embed.add_field(name="Prix actuel", value=f"**{ad.price:.0f} €**" if ad.price else "N/A", inline=True)
        location_str = ad.location.city_label or ad.location.department_name or "N/A"
        embed.add_field(name="Localisation", value=location_str, inline=True)
        embed.set_footer(text="Tu seras notifié si le prix baisse !")

        if ad.images and len(ad.images) > 0:
            embed.set_thumbnail(url=ad.images[0])

        await interaction.followup.send(embed=embed)

    @fav_group.command(name="list", description="Voir toutes tes annonces suivies")
    async def fav_list(self, interaction: discord.Interaction):
        user_favs = [f for f in self.favorites if f["user_id"] == interaction.user.id]

        if not user_favs:
            await interaction.response.send_message("Tu ne suis aucune annonce. Utilise `/fav add <url>` pour commencer.")
            return

        embed = discord.Embed(title="Tes annonces suivies", color=0x3498DB)

        for fav in user_favs:
            initial = fav.get("initial_price")
            current = fav.get("last_price")

            price_text = f"**{current:.0f} €**" if current else "N/A"
            if initial and current and current < initial:
                drop = initial - current
                price_text += f" (~~{initial:.0f}€~~ → -{drop:.0f}€)"
            elif initial and current and current == initial:
                price_text += " (stable)"

            embed.add_field(
                name=fav.get("title", "Annonce")[:100],
                value=f"{price_text}\n[Voir l'annonce]({fav.get('url', '#')})",
                inline=False,
            )

        embed.set_footer(text=f"{len(user_favs)} annonce(s) suivie(s) | Vérification toutes les {FAV_CHECK_INTERVAL // 60} min")
        await interaction.response.send_message(embed=embed)

    @fav_group.command(name="remove", description="Arrêter de suivre une annonce")
    @app_commands.describe(url="Lien de l'annonce à ne plus suivre")
    async def fav_remove(self, interaction: discord.Interaction, url: str):
        ad_id = None
        try:
            parts = url.rstrip("/").split("/")
            for part in reversed(parts):
                if part.isdigit():
                    ad_id = int(part)
                    break
        except Exception:
            pass

        if not ad_id:
            await interaction.response.send_message("URL invalide.")
            return

        before = len(self.favorites)
        self.favorites = [f for f in self.favorites if not (f["ad_id"] == ad_id and f["user_id"] == interaction.user.id)]

        if len(self.favorites) == before:
            await interaction.response.send_message("Tu ne suis pas cette annonce.")
            return

        save_favorites(self.favorites)
        await interaction.response.send_message("Annonce retirée de tes favoris.")

    @fav_group.command(name="clear", description="Supprimer tous tes favoris")
    async def fav_clear(self, interaction: discord.Interaction):
        before = len(self.favorites)
        self.favorites = [f for f in self.favorites if f["user_id"] != interaction.user.id]

        removed = before - len(self.favorites)
        if removed == 0:
            await interaction.response.send_message("Tu n'as aucun favori à supprimer.")
            return

        save_favorites(self.favorites)
        await interaction.response.send_message(f"{removed} favori(s) supprimé(s).")


async def setup(bot: commands.Bot):
    await bot.add_cog(FavoritesCog(bot))
