import discord
from discord import app_commands
from discord.ext import commands
import httpx

import lbc


# ─── Toutes les catégories LeBonCoin organisées ───

ALL_CATEGORIES = {
    # Électronique
    "Toute l'électronique": lbc.Category.ELECTRONIQUE,
    "Ordinateurs": lbc.Category.ELECTRONIQUE_ORDINATEURS,
    "Accessoires informatique": lbc.Category.ELECTRONIQUE_ACCESSOIRES_INFORMATIQUE,
    "Tablettes & Liseuses": lbc.Category.ELECTRONIQUE_TABLETTES_ET_LISEUSES,
    "Photo, Audio & Vidéo": lbc.Category.ELECTRONIQUE_PHOTO_AUDIO_ET_VIDEO,
    "Téléphones & Objets connectés": lbc.Category.ELECTRONIQUE_TELEPHONES_ET_OBJETS_CONNECTES,
    "Accessoires téléphone": lbc.Category.ELECTRONIQUE_ACCESSOIRES_TELEPHONE_ET_OBJETS_CONNECTES,
    "Consoles": lbc.Category.ELECTRONIQUE_CONSOLES,
    "Jeux vidéo": lbc.Category.ELECTRONIQUE_JEUX_VIDEO,
    "Électroménager (tech)": lbc.Category.ELECTRONIQUE_ELECTROMENAGER,
    # Véhicules
    "Véhicules": lbc.Category.VEHICULES,
    "Voitures": lbc.Category.VEHICULES_VOITURES,
    "Motos": lbc.Category.VEHICULES_MOTOS,
    "Vélos": lbc.Category.VEHICULES_VELOS,
    "Équipement auto": lbc.Category.VEHICULES_EQUIPEMENT_AUTO,
    # Mode
    "Mode": lbc.Category.MODE,
    "Vêtements": lbc.Category.MODE_VETEMENTS,
    "Chaussures": lbc.Category.MODE_CHAUSSURES,
    "Accessoires & Bagagerie": lbc.Category.MODE_ACCESSOIRES_ET_BAGAGERIE,
    "Montres & Bijoux": lbc.Category.MODE_MONTRES_ET_BIJOUX,
    # Maison & Jardin
    "Maison & Jardin": lbc.Category.MAISON_ET_JARDIN,
    "Ameublement": lbc.Category.MAISON_ET_JARDIN_AMEUBLEMENT,
    "Électroménager (maison)": lbc.Category.MAISON_ET_JARDIN_ELECTROMENAGER,
    "Décoration": lbc.Category.MAISON_ET_JARDIN_DECORATION,
    "Bricolage": lbc.Category.MAISON_ET_JARDIN_BRICOLAGE,
    # Loisirs
    "Loisirs": lbc.Category.LOISIRS,
    "Sport & Plein air": lbc.Category.LOISIRS_SPORT_ET_PLEIN_AIR,
    "Instruments de musique": lbc.Category.LOISIRS_INSTRUMENTS_DE_MUSIQUE,
    "Livres": lbc.Category.LOISIRS_LIVRES,
    "Collection": lbc.Category.LOISIRS_COLLECTION,
    "Jeux & Jouets": lbc.Category.LOISIRS_JEUX_ET_JOUETS,
    # Famille
    "Famille": lbc.Category.FAMILLE,
    "Équipement bébé": lbc.Category.FAMILLE_EQUIPEMENT_BEBE,
    "Vêtements bébé": lbc.Category.FAMILLE_VETEMENTS_BEBE,
    # Immobilier
    "Immobilier": lbc.Category.IMMOBILIER,
    "Ventes immobilières": lbc.Category.IMMOBILIER_VENTES_IMMOBILIERES,
    "Locations": lbc.Category.IMMOBILIER_LOCATIONS,
    # Autres
    "Toutes catégories": lbc.Category.TOUTES_CATEGORIES,
    "Animaux": lbc.Category.ANIMAUX,
    "Matériel professionnel": lbc.Category.MATERIEL_PROFESSIONNEL,
    "Dons": lbc.Category.DONS,
    "Divers": lbc.Category.DIVERS,
}

# Garde la compatibilité avec les alertes existantes
TECH_CATEGORIES = {k: v for k, v in ALL_CATEGORIES.items()}

SORT_OPTIONS = {
    "Plus récent": lbc.Sort.NEWEST,
    "Moins cher": lbc.Sort.CHEAPEST,
    "Plus cher": lbc.Sort.EXPENSIVE,
    "Pertinence": lbc.Sort.RELEVANCE,
}

OWNER_OPTIONS = {
    "Tous": lbc.OwnerType.ALL,
    "Particulier": lbc.OwnerType.PRIVATE,
    "Professionnel": lbc.OwnerType.PRO,
}


# ─── Géocodage ───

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


# ─── Helpers pour extraire les infos d'une annonce ───

def get_ad_attribute(ad: lbc.Ad, key: str) -> str | None:
    """Récupère la valeur lisible d'un attribut d'annonce."""
    for attr in ad.attributes:
        if attr.key == key:
            return attr.value_label or attr.value
    return None


def build_ad_embed(ad: lbc.Ad, rank: int = None, avg_price: float = None) -> discord.Embed:
    """Construit un embed Discord riche pour une annonce."""
    price_str = f"{ad.price:.0f} €" if ad.price else "Prix non renseigné"
    location_str = f"{ad.location.city_label or ad.location.department_name or 'N/A'}"

    # Couleur basée sur le deal score si prix moyen dispo
    color = 0xF56B2A
    deal_indicator = ""
    if ad.price and avg_price and avg_price > 0:
        ratio = ad.price / avg_price
        if ratio <= 0.6:
            color = 0x00FF00  # Vert vif — super deal
            deal_indicator = " | SUPER DEAL"
        elif ratio <= 0.8:
            color = 0x2ECC71  # Vert — bon prix
            deal_indicator = " | Bon prix"
        elif ratio <= 1.0:
            color = 0xF39C12  # Orange — prix correct
            deal_indicator = " | Prix correct"
        else:
            color = 0xE74C3C  # Rouge — au-dessus du marché
            deal_indicator = " | Au-dessus du marché"

    title_prefix = f"#{rank} — " if rank else ""
    embed = discord.Embed(
        title=f"{title_prefix}{ad.subject[:240]}",
        url=ad.url,
        description=ad.body[:200] + "..." if ad.body and len(ad.body) > 200 else (ad.body or ""),
        color=color,
    )

    # Prix + deal score
    embed.add_field(name="Prix", value=f"**{price_str}**{deal_indicator}", inline=True)
    embed.add_field(name="Localisation", value=location_str, inline=True)
    embed.add_field(name="Date", value=ad.first_publication_date[:10] if ad.first_publication_date else "N/A", inline=True)

    # Attributs enrichis
    condition = get_ad_attribute(ad, "item_condition")
    shipping = get_ad_attribute(ad, "shippable")
    brand = ad.brand

    details = []
    if condition:
        details.append(f"**État:** {condition}")
    if brand:
        details.append(f"**Marque:** {brand}")
    if shipping and shipping.lower() == "oui":
        details.append("**Livraison:** Disponible")

    if details:
        embed.add_field(name="Détails", value=" | ".join(details), inline=False)

    if ad.images and len(ad.images) > 0:
        embed.set_thumbnail(url=ad.images[0])

    embed.set_footer(text=f"ID: {ad.id} | {ad.category_name or 'N/A'}")
    return embed


# ─── Pagination avec boutons ───

class PaginationView(discord.ui.View):
    """Vue avec boutons pour naviguer entre les pages de résultats."""

    def __init__(self, ads: list, header: str, per_page: int = 5, avg_price: float = None):
        super().__init__(timeout=300)
        self.ads = ads
        self.header = header
        self.per_page = per_page
        self.avg_price = avg_price
        self.page = 0
        self.max_page = max(0, (len(ads) - 1) // per_page)
        self._update_buttons()

    def _update_buttons(self):
        self.prev_btn.disabled = self.page <= 0
        self.next_btn.disabled = self.page >= self.max_page

    def get_embeds(self) -> list[discord.Embed]:
        start = self.page * self.per_page
        end = start + self.per_page
        page_ads = self.ads[start:end]
        return [build_ad_embed(ad, rank=start + i + 1, avg_price=self.avg_price) for i, ad in enumerate(page_ads)]

    def get_content(self) -> str:
        return f"{self.header}\n*Page {self.page + 1}/{self.max_page + 1} — {len(self.ads)} résultat(s)*"

    @discord.ui.button(label="< Précédent", style=discord.ButtonStyle.secondary)
    async def prev_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.page = max(0, self.page - 1)
        self._update_buttons()
        await interaction.response.edit_message(content=self.get_content(), embeds=self.get_embeds(), view=self)

    @discord.ui.button(label="Suivant >", style=discord.ButtonStyle.secondary)
    async def next_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.page = min(self.max_page, self.page + 1)
        self._update_buttons()
        await interaction.response.edit_message(content=self.get_content(), embeds=self.get_embeds(), view=self)


# ─── Autocomplete catégorie ───

async def category_autocomplete(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    """Autocomplete pour les catégories — filtre en temps réel."""
    current_lower = current.lower()
    matches = [
        app_commands.Choice(name=name, value=name)
        for name in ALL_CATEGORIES
        if current_lower in name.lower()
    ]
    return matches[:25]  # Discord limite à 25


# ─── Cog principal ───

class SearchCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.client = lbc.Client(request_verify=False)

    @app_commands.command(name="search", description="Rechercher des annonces sur Leboncoin")
    @app_commands.describe(
        query="Mots-clés de recherche (ex: iPhone 15, RTX 4070, PS5...)",
        categorie="Catégorie (tape pour filtrer — défaut: Toutes catégories)",
        prix_min="Prix minimum en euros",
        prix_max="Prix maximum en euros",
        tri="Trier par (défaut: Plus récent)",
        nombre="Nombre de résultats (1-25, défaut: 10)",
        ville="Ville pour filtrer par localisation (ex: Paris, Lyon...)",
        rayon="Rayon de recherche en km (défaut: 30)",
        vendeur="Type de vendeur (défaut: Tous)",
        livraison="Uniquement les annonces avec livraison",
    )
    @app_commands.autocomplete(categorie=category_autocomplete)
    @app_commands.choices(
        tri=[
            app_commands.Choice(name=name, value=name)
            for name in SORT_OPTIONS
        ],
        vendeur=[
            app_commands.Choice(name=name, value=name)
            for name in OWNER_OPTIONS
        ],
    )
    async def search(
        self,
        interaction: discord.Interaction,
        query: str,
        categorie: str = "Toutes catégories",
        prix_min: int = None,
        prix_max: int = None,
        tri: str = "Plus récent",
        nombre: app_commands.Range[int, 1, 25] = 10,
        ville: str = None,
        rayon: app_commands.Range[int, 1, 200] = 30,
        vendeur: str = "Tous",
        livraison: bool = False,
    ):
        await interaction.response.defer()

        category = ALL_CATEGORIES.get(categorie, lbc.Category.TOUTES_CATEGORIES)
        sort = SORT_OPTIONS.get(tri, lbc.Sort.NEWEST)
        owner_type = OWNER_OPTIONS.get(vendeur, lbc.OwnerType.ALL)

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
            city_obj.radius = rayon * 1000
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
                owner_type=owner_type if vendeur != "Tous" else None,
                shippable=True if livraison else None,
                locations=locations,
                **kwargs,
            )
        except Exception as e:
            await interaction.followup.send(f"Erreur lors de la recherche: {e}")
            return

        if not result.ads:
            await interaction.followup.send(f"Aucun résultat pour **{query}**.")
            return

        # Calcul du prix moyen pour le deal scoring
        prices = [ad.price for ad in result.ads if ad.price]
        avg_price = sum(prices) / len(prices) if prices else None

        # Header avec infos de recherche
        header = f"**{query}** — {result.total or len(result.ads)} résultat(s)"
        filters = []
        if prix_min or prix_max:
            filters.append(f"Prix: {prix_min or 0}€ - {prix_max or '..'}€")
        if city_label:
            filters.append(f"{city_label} ({rayon} km)")
        if vendeur != "Tous":
            filters.append(vendeur)
        if livraison:
            filters.append("Livraison dispo")
        if categorie != "Toutes catégories":
            filters.append(categorie)
        if filters:
            header += " | " + " | ".join(filters)
        if avg_price:
            header += f"\nPrix moyen: **{avg_price:.0f} €**"

        # Pagination si > 5 résultats
        ads_list = result.ads[:nombre]
        if len(ads_list) > 5:
            view = PaginationView(ads_list, header, per_page=5, avg_price=avg_price)
            await interaction.followup.send(content=view.get_content(), embeds=view.get_embeds(), view=view)
        else:
            embeds = [build_ad_embed(ad, rank=i + 1, avg_price=avg_price) for i, ad in enumerate(ads_list)]
            await interaction.followup.send(content=header, embeds=embeds)


async def setup(bot: commands.Bot):
    await bot.add_cog(SearchCog(bot))
