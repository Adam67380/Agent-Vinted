import json
import os
import time
from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands, tasks

import lbc

from config import ALERT_CHANNEL_ID, ALERT_INTERVAL
from cogs.search import ALL_CATEGORIES, SORT_OPTIONS, OWNER_OPTIONS, build_ad_embed, geocode_city, category_autocomplete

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
        category = ALL_CATEGORIES.get(alert.get("category", "Toutes catégories"), lbc.Category.TOUTES_CATEGORIES)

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

        owner_type = None
        vendeur = alert.get("vendeur", "Tous")
        if vendeur != "Tous":
            owner_type = OWNER_OPTIONS.get(vendeur)

        result = self.client.search(
            text=alert["query"],
            category=category,
            sort=lbc.Sort.NEWEST,
            limit=10,
            limit_alu=0,
            ad_type=lbc.AdType.OFFER,
            owner_type=owner_type,
            shippable=True if alert.get("livraison") else None,
            locations=locations,
            **kwargs,
        )

        if not result.ads:
            return

        seen_ids = set(alert.get("seen_ids", []))
        new_ads = [ad for ad in result.ads if ad.id not in seen_ids]

        if not new_ads:
            return

        # Mettre à jour les IDs vus (garder les 200 derniers)
        new_seen = seen_ids | {ad.id for ad in new_ads}
        alert["seen_ids"] = list(new_seen)[-200:]

        # Prix moyen pour le deal scoring
        prices = [ad.price for ad in result.ads if ad.price]
        avg_price = sum(prices) / len(prices) if prices else None

        # Envoyer les notifications (max 5 par scan)
        embeds = [build_ad_embed(ad, avg_price=avg_price) for ad in new_ads[:5]]
        user_mention = f"<@{alert['user_id']}>"
        header = f"**Alerte: {alert['query']}** — {len(new_ads)} nouvelle(s) annonce(s) ! {user_mention}"
        if alert.get("ville"):
            header += f" | {alert['ville']}"

        await channel.send(content=header, embeds=embeds)

    # --- Commandes slash ---

    alert_group = app_commands.Group(name="alert", description="Gérer les alertes Leboncoin")

    @alert_group.command(name="add", description="Ajouter une alerte pour être notifié des nouvelles annonces")
    @app_commands.describe(
        query="Mots-clés (ex: RTX 4070, iPhone 15, PS5...)",
        categorie="Catégorie (tape pour filtrer)",
        prix_min="Prix minimum en euros",
        prix_max="Prix maximum en euros",
        ville="Ville pour filtrer par localisation",
        rayon="Rayon de recherche en km (défaut: 30)",
        vendeur="Type de vendeur (défaut: Tous)",
        livraison="Uniquement les annonces avec livraison",
    )
    @app_commands.autocomplete(categorie=category_autocomplete)
    @app_commands.choices(
        vendeur=[
            app_commands.Choice(name=name, value=name)
            for name in OWNER_OPTIONS
        ],
    )
    async def alert_add(
        self,
        interaction: discord.Interaction,
        query: str,
        categorie: str = "Toutes catégories",
        prix_min: int = None,
        prix_max: int = None,
        ville: str = None,
        rayon: app_commands.Range[int, 1, 200] = 30,
        vendeur: str = "Tous",
        livraison: bool = False,
    ):
        alert = {
            "id": int(time.time() * 1000),
            "user_id": interaction.user.id,
            "query": query,
            "category": categorie,
            "prix_min": prix_min,
            "prix_max": prix_max,
            "vendeur": vendeur,
            "livraison": livraison,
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

        # Résumé de l'alerte
        infos = [f"**{query}**", f"Catégorie: {categorie}"]
        if prix_min or prix_max:
            infos.append(f"Prix: {prix_min or 0}€ - {prix_max or '..'}€")
        if alert.get("ville"):
            infos.append(f"{alert['ville']} ({rayon} km)")
        if vendeur != "Tous":
            infos.append(f"Vendeur: {vendeur}")
        if livraison:
            infos.append("Livraison uniquement")

        embed = discord.Embed(
            title="Alerte créée",
            description="\n".join(infos),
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
            parts = [alert.get('category', 'Toutes')]
            if alert.get("prix_min") or alert.get("prix_max"):
                parts.append(f"{alert.get('prix_min', 0)}€ - {alert.get('prix_max', '..')}€")
            if alert.get("ville"):
                parts.append(f"{alert['ville']} ({alert.get('rayon', 30)} km)")
            if alert.get("vendeur", "Tous") != "Tous":
                parts.append(alert["vendeur"])
            if alert.get("livraison"):
                parts.append("Livraison")

            embed.add_field(
                name=f"#{alert['id']} — {alert['query']}",
                value=" | ".join(parts),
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
