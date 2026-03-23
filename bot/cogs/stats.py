import discord
from discord import app_commands
from discord.ext import commands

import lbc

from cogs.search import ALL_CATEGORIES, OWNER_OPTIONS, geocode_city, category_autocomplete


class StatsCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.client = lbc.Client(request_verify=False)

    @app_commands.command(name="stats", description="Analyse du marché : prix moyen, fourchette, nombre d'annonces")
    @app_commands.describe(
        query="Produit à analyser (ex: iPhone 15 Pro, RTX 4070...)",
        categorie="Catégorie (tape pour filtrer)",
        ville="Ville pour analyse locale",
        rayon="Rayon en km (défaut: 30)",
        vendeur="Type de vendeur",
    )
    @app_commands.autocomplete(categorie=category_autocomplete)
    @app_commands.choices(
        vendeur=[
            app_commands.Choice(name=name, value=name)
            for name in OWNER_OPTIONS
        ],
    )
    async def stats(
        self,
        interaction: discord.Interaction,
        query: str,
        categorie: str = "Toutes catégories",
        ville: str = None,
        rayon: app_commands.Range[int, 1, 200] = 30,
        vendeur: str = "Tous",
    ):
        await interaction.response.defer()

        category = ALL_CATEGORIES.get(categorie, lbc.Category.TOUTES_CATEGORIES)
        owner_type = OWNER_OPTIONS.get(vendeur)

        locations = None
        city_label = None
        if ville:
            city_obj = await geocode_city(ville)
            if city_obj is None:
                await interaction.followup.send(f"Impossible de trouver la ville **{ville}**.")
                return
            city_obj.radius = rayon * 1000
            city_label = city_obj.city
            locations = [city_obj]

        try:
            result = self.client.search(
                text=query,
                category=category,
                sort=lbc.Sort.CHEAPEST,
                limit=35,
                limit_alu=0,
                ad_type=lbc.AdType.OFFER,
                owner_type=owner_type if vendeur != "Tous" else None,
                locations=locations,
            )
        except Exception as e:
            await interaction.followup.send(f"Erreur: {e}")
            return

        if not result.ads:
            await interaction.followup.send(f"Aucun résultat pour **{query}**.")
            return

        prices = sorted([ad.price for ad in result.ads if ad.price])
        total = result.total or len(result.ads)

        if not prices:
            await interaction.followup.send(f"Pas de prix disponibles pour **{query}**.")
            return

        avg = sum(prices) / len(prices)
        median = prices[len(prices) // 2]
        min_price = prices[0]
        max_price = prices[-1]

        # Prix "bonne affaire" = 25ème percentile
        good_deal = prices[len(prices) // 4] if len(prices) >= 4 else min_price

        # Distribution des prix
        brackets = []
        if len(prices) >= 4:
            step = (max_price - min_price) / 4
            for i in range(4):
                low = min_price + step * i
                high = min_price + step * (i + 1)
                count = sum(1 for p in prices if low <= p <= high)
                bar = "█" * max(1, count * 10 // len(prices))
                brackets.append(f"`{low:>6.0f}€ - {high:>6.0f}€` {bar} ({count})")

        # Top 3 meilleures affaires
        cheapest_ads = result.ads[:3]
        deals_text = ""
        for i, ad in enumerate(cheapest_ads):
            if ad.price:
                loc = ad.location.city_label or "N/A"
                deals_text += f"**{i+1}.** [{ad.subject[:50]}]({ad.url}) — **{ad.price:.0f} €** ({loc})\n"

        # Construire l'embed
        embed = discord.Embed(
            title=f"Analyse de marché : {query}",
            color=0x9B59B6,
        )

        location_text = f" ({city_label}, {rayon} km)" if city_label else " (France entière)"
        embed.description = f"**{total}** annonces trouvées{location_text}"

        embed.add_field(name="Prix moyen", value=f"**{avg:.0f} €**", inline=True)
        embed.add_field(name="Prix médian", value=f"**{median:.0f} €**", inline=True)
        embed.add_field(name="Bonne affaire sous", value=f"**{good_deal:.0f} €**", inline=True)
        embed.add_field(name="Min", value=f"{min_price:.0f} €", inline=True)
        embed.add_field(name="Max", value=f"{max_price:.0f} €", inline=True)
        embed.add_field(name="Échantillon", value=f"{len(prices)} annonces", inline=True)

        if brackets:
            embed.add_field(name="Distribution des prix", value="\n".join(brackets), inline=False)

        if deals_text:
            embed.add_field(name="Top 3 — Meilleurs prix", value=deals_text, inline=False)

        # Conseil
        conseil = f"Un bon prix pour **{query}** serait sous **{good_deal:.0f} €**. "
        conseil += f"Le prix médian est à **{median:.0f} €**. "
        if city_label:
            conseil += f"Configure une alerte avec `/alert add {query} ville:{city_label}` pour être notifié !"
        else:
            conseil += f"Configure une alerte avec `/alert add {query}` pour être notifié !"
        embed.add_field(name="Conseil", value=conseil, inline=False)

        embed.set_footer(text="Basé sur les annonces actuellement en ligne")

        await interaction.followup.send(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(StatsCog(bot))
