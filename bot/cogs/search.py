import discord
from discord import app_commands
from discord.ext import commands
import httpx

import lbc


# Catégories tech disponibles pour l'autocomplétion
TECH_CATEGORIES = {
    "Toute l'électronique": lbc.Category.ELECTRONIQUE,
    "Ordinateurs": lbc.Category.ELECTRONIQUE_ORDINATEURS,
    "Accessoires informatique": lbc.Category.ELECTRONIQUE_ACCESSOIRES_INFORMATIQUE,
    "Tablettes & Liseuses": lbc.Category.ELECTRONIQUE_TABLETTES_ET_LISEUSES,
    "Photo, Audio & Vidéo": lbc.Category.ELECTRONIQUE_PHOTO_AUDIO_ET_VIDEO,
    "Téléphones & Objets connectés": lbc.Category.ELECTRONIQUE_TELEPHONES_ET_OBJETS_CONNECTES,
    "Accessoires téléphone": lbc.Category.ELECTRONIQUE_ACCESSOIRES_TELEPHONE_ET_OBJETS_CONNECTES,
    "Consoles": lbc.Category.ELECTRONIQUE_CONSOLES,
    "Jeux vidéo": lbc.Category.ELECTRONIQUE_JEUX_VIDEO,
    "Électroménager": lbc.Category.ELECTRONIQUE_ELECTROMENAGER,
}

SORT_OPTIONS = {
    "Plus récent": lbc.Sort.NEWEST,
    "Moins cher": lbc.Sort.CHEAPEST,
    "Plus cher": lbc.Sort.EXPENSIVE,
    "Pertinence": lbc.Sort.RELEVANCE,
}


async def geocode_city(city_name: str) -> lbc.City | None:
    """Géocode un nom de ville via l'API adresse.data.gouv.fr et retourne un objet lbc.City."""
    try:
        async with httpx.AsyncClient() as http:
            resp = await http.get(
                "https://api-adresse.data.gouv.fr/search/",
                params={"q": city_name, "type": "municipality", "limit": 1},
                timeout=10,
            )
            resp.raise_for_status()
            data = resp.json()
            if not data.get("features"):
                return None
            coords = data["features"][0]["geometry"]["coordinates"]
            label = data["features"][0]["properties"].get("city", city_name)
            return lbc.City(lat=coords[1], lng=coords[0], city=label)
    except Exception:
        return None


def build_ad_embed(ad: lbc.Ad) -> discord.Embed:
    """Construit un embed Discord pour une annonce."""
    price_str = f"{ad.price:.0f} €" if ad.price else "Prix non renseigné"
    location_str = f"{ad.location.city_label or ad.location.department_name or 'N/A'}"

    embed = discord.Embed(
        title=ad.subject[:256],
        url=ad.url,
        description=ad.body[:300] + "..." if ad.body and len(ad.body) > 300 else (ad.body or ""),
        color=0xF56B2A,
    )
    embed.add_field(name="Prix", value=price_str, inline=True)
    embed.add_field(name="Localisation", value=location_str, inline=True)
    embed.add_field(name="Date", value=ad.first_publication_date[:10] if ad.first_publication_date else "N/A", inline=True)

    if ad.images and len(ad.images) > 0:
        embed.set_thumbnail(url=ad.images[0])

    embed.set_footer(text=f"ID: {ad.id}")
    return embed


class SearchCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.client = lbc.Client(request_verify=False)

    @app_commands.command(name="search", description="Rechercher des annonces tech sur Leboncoin")
    @app_commands.describe(
        query="Mots-clés de recherche (ex: iPhone 15, RTX 4070, PS5...)",
        categorie="Catégorie tech (défaut: Toute l'électronique)",
        prix_min="Prix minimum en euros",
        prix_max="Prix maximum en euros",
        tri="Trier par (défaut: Plus récent)",
        nombre="Nombre de résultats (1-10, défaut: 5)",
        ville="Ville pour filtrer par localisation (ex: Paris, Lyon, Marseille...)",
        rayon="Rayon de recherche autour de la ville en km (défaut: 30)",
    )
    @app_commands.choices(
        categorie=[
            app_commands.Choice(name=name, value=name)
            for name in TECH_CATEGORIES
        ],
        tri=[
            app_commands.Choice(name=name, value=name)
            for name in SORT_OPTIONS
        ],
    )
    async def search(
        self,
        interaction: discord.Interaction,
        query: str,
        categorie: str = "Toute l'électronique",
        prix_min: int = None,
        prix_max: int = None,
        tri: str = "Plus récent",
        nombre: app_commands.Range[int, 1, 10] = 5,
        ville: str = None,
        rayon: app_commands.Range[int, 1, 200] = 30,
    ):
        await interaction.response.defer()

        category = TECH_CATEGORIES.get(categorie, lbc.Category.ELECTRONIQUE)
        sort = SORT_OPTIONS.get(tri, lbc.Sort.NEWEST)

        kwargs = {}
        if prix_min is not None or prix_max is not None:
            kwargs["price"] = (prix_min or 0, prix_max or 999999)

        locations = None
        city_label = None
        if ville:
            city_obj = await geocode_city(ville)
            if city_obj is None:
                await interaction.followup.send(f"Impossible de trouver la ville **{ville}**. Vérifie l'orthographe.")
                return
            city_obj.radius = rayon * 1000  # km → mètres
            city_label = city_obj.city
            locations = [city_obj]

        try:
            result = self.client.search(
                text=query,
                category=category,
                sort=sort,
                limit=nombre,
                limit_alu=0,
                ad_type=lbc.AdType.OFFER,
                locations=locations,
                **kwargs,
            )
        except Exception as e:
            await interaction.followup.send(f"Erreur lors de la recherche: {e}")
            return

        if not result.ads:
            await interaction.followup.send(f"Aucun résultat pour **{query}**.")
            return

        embeds = [build_ad_embed(ad) for ad in result.ads[:nombre]]

        header = f"**{query}** — {result.total or len(result.ads)} résultat(s) trouvé(s)"
        if prix_min or prix_max:
            header += f" | Prix: {prix_min or 0}€ - {prix_max or '∞'}€"
        if city_label:
            header += f" | 📍 {city_label} ({rayon} km)"

        await interaction.followup.send(content=header, embeds=embeds[:10])


async def setup(bot: commands.Bot):
    await bot.add_cog(SearchCog(bot))
