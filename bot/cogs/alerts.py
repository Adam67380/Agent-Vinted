import json
import os
import time
from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands, tasks

import lbc

from config import ALERT_CHANNEL_ID, ALERT_INTERVAL
from cogs.search import TECH_CATEGORIES, SORT_OPTIONS, build_ad_embed, geocode_city

ALERTS_FILE = os.path.join(os.path.dirname(__file__), '..', 'alerts.json')


def load_alerts() -> list[dict]:
    if os.path.exists(ALERTS_FILE):
        with open(ALERTS_FILE, 'r') as f:
            return json.load(f)
    return []


def save_alerts(alerts: list[dict]):
    with open(ALERTS_FILE, 'w') as f:
        json.dump(alerts, f, indent=2, ensure_ascii=False)


class AlertsCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.client = lbc.Client(request_verify=False)
        self.alerts = load_alerts()
        self.scanner.start()

    def cog_unload(self):
        self.scanner.cancel()

    @tasks.loop(seconds=ALERT_INTERVAL)
    async def scanner(self):
        """Scan périodique de toutes les alertes actives."""
        if not self.alerts:
            return

        channel = self.bot.get_channel(ALERT_CHANNEL_ID)
        if not channel:
            return

        for alert in self.alerts:
            try:
                await self._check_alert(alert, channel)
            except Exception as e:
                print(f"Erreur scan alerte '{alert['query']}': {e}")

        save_alerts(self.alerts)

    @scanner.before_loop
    async def before_scanner(self):
        await self.bot.wait_until_ready()

    async def _check_alert(self, alert: dict, channel: discord.TextChannel):
        """Vérifie une alerte et envoie les nouvelles annonces."""
        category = TECH_CATEGORIES.get(alert.get("category", "Toute l'électronique"), lbc.Category.ELECTRONIQUE)

        kwargs = {}
        if alert.get("prix_min") is not None or alert.get("prix_max") is not None:
            kwargs["price"] = (alert.get("prix_min", 0), alert.get("prix_max", 999999))

        locations = None
        if alert.get("ville_lat") is not None and alert.get("ville_lng") is not None:
            city_obj = lbc.City(
                lat=alert["ville_lat"],
                lng=alert["ville_lng"],
                radius=alert.get("rayon", 30) * 1000,
                city=alert.get("ville"),
            )
            locations = [city_obj]

        result = self.client.search(
            text=alert["query"],
            category=category,
            sort=lbc.Sort.NEWEST,
            limit=10,
            limit_alu=0,
            ad_type=lbc.AdType.OFFER,
            locations=locations,
            **kwargs,
        )

        if not result.ads:
            return

        seen_ids = set(alert.get("seen_ids", []))
        new_ads = [ad for ad in result.ads if ad.id not in seen_ids]

        if not new_ads:
            return

        # Mettre à jour les IDs vus (garder les 200 derniers pour éviter un fichier trop gros)
        new_seen = seen_ids | {ad.id for ad in new_ads}
        alert["seen_ids"] = list(new_seen)[-200:]

        # Envoyer les notifications (max 5 par scan)
        embeds = [build_ad_embed(ad) for ad in new_ads[:5]]
        user_mention = f"<@{alert['user_id']}>"
        header = f"🔔 **Alerte: {alert['query']}** — {len(new_ads)} nouvelle(s) annonce(s) ! {user_mention}"

        await channel.send(content=header, embeds=embeds)

    # --- Commandes slash ---

    alert_group = app_commands.Group(name="alert", description="Gérer les alertes Leboncoin")

    @alert_group.command(name="add", description="Ajouter une alerte pour être notifié des nouvelles annonces")
    @app_commands.describe(
        query="Mots-clés (ex: RTX 4070, iPhone 15, PS5...)",
        categorie="Catégorie tech",
        prix_min="Prix minimum en euros",
        prix_max="Prix maximum en euros",
        ville="Ville pour filtrer par localisation (ex: Paris, Lyon, Marseille...)",
        rayon="Rayon de recherche autour de la ville en km (défaut: 30)",
    )
    @app_commands.choices(
        categorie=[
            app_commands.Choice(name=name, value=name)
            for name in TECH_CATEGORIES
        ],
    )
    async def alert_add(
        self,
        interaction: discord.Interaction,
        query: str,
        categorie: str = "Toute l'électronique",
        prix_min: int = None,
        prix_max: int = None,
        ville: str = None,
        rayon: app_commands.Range[int, 1, 200] = 30,
    ):
        alert = {
            "id": int(time.time() * 1000),
            "user_id": interaction.user.id,
            "query": query,
            "category": categorie,
            "prix_min": prix_min,
            "prix_max": prix_max,
            "seen_ids": [],
            "created_at": int(time.time()),
        }

        if ville:
            city_obj = await geocode_city(ville)
            if city_obj is None:
                await interaction.response.send_message(f"Impossible de trouver la ville **{ville}**. Vérifie l'orthographe.")
                return
            alert["ville"] = city_obj.city
            alert["ville_lat"] = city_obj.lat
            alert["ville_lng"] = city_obj.lng
            alert["rayon"] = rayon

        self.alerts.append(alert)
        save_alerts(self.alerts)

        price_info = ""
        if prix_min or prix_max:
            price_info = f" | Prix: {prix_min or 0}€ - {prix_max or '∞'}€"

        location_info = ""
        if alert.get("ville"):
            location_info = f"\n📍 {alert['ville']} ({rayon} km)"

        embed = discord.Embed(
            title="Alerte créée",
            description=f"**{query}**\nCatégorie: {categorie}{price_info}{location_info}",
            color=0x2ECC71,
        )
        embed.set_footer(text=f"ID: {alert['id']} | Scan toutes les {ALERT_INTERVAL}s")

        await interaction.response.send_message(embed=embed)

    @alert_group.command(name="list", description="Voir toutes tes alertes actives")
    async def alert_list(self, interaction: discord.Interaction):
        user_alerts = [a for a in self.alerts if a["user_id"] == interaction.user.id]

        if not user_alerts:
            await interaction.response.send_message("Tu n'as aucune alerte active.")
            return

        embed = discord.Embed(title="Tes alertes actives", color=0x3498DB)

        for alert in user_alerts:
            price_info = ""
            if alert.get("prix_min") or alert.get("prix_max"):
                price_info = f" | {alert.get('prix_min', 0)}€ - {alert.get('prix_max', '∞')}€"

            location_info = ""
            if alert.get("ville"):
                location_info = f" | 📍 {alert['ville']} ({alert.get('rayon', 30)} km)"

            embed.add_field(
                name=f"#{alert['id']}",
                value=f"**{alert['query']}** — {alert.get('category', 'Électronique')}{price_info}{location_info}",
                inline=False,
            )

        await interaction.response.send_message(embed=embed)

    @alert_group.command(name="remove", description="Supprimer une alerte")
    @app_commands.describe(alert_id="L'ID de l'alerte à supprimer (visible avec /alert list)")
    async def alert_remove(self, interaction: discord.Interaction, alert_id: str):
        try:
            target_id = int(alert_id)
        except ValueError:
            await interaction.response.send_message("ID invalide.")
            return

        before_count = len(self.alerts)
        self.alerts = [a for a in self.alerts if not (a["id"] == target_id and a["user_id"] == interaction.user.id)]

        if len(self.alerts) == before_count:
            await interaction.response.send_message("Alerte introuvable ou elle ne t'appartient pas.")
            return

        save_alerts(self.alerts)
        await interaction.response.send_message(f"Alerte `{target_id}` supprimée.")

    @alert_group.command(name="clear", description="Supprimer toutes tes alertes")
    async def alert_clear(self, interaction: discord.Interaction):
        before_count = len(self.alerts)
        self.alerts = [a for a in self.alerts if a["user_id"] != interaction.user.id]

        removed = before_count - len(self.alerts)
        if removed == 0:
            await interaction.response.send_message("Tu n'as aucune alerte à supprimer.")
            return

        save_alerts(self.alerts)
        await interaction.response.send_message(f"{removed} alerte(s) supprimée(s).")


async def setup(bot: commands.Bot):
    await bot.add_cog(AlertsCog(bot))
