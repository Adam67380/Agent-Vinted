# TrackHunter — Outil de prospection tracking digital

> Trouvez automatiquement des entreprises locales dont le site web ne possède pas de tracking correctement configuré (GTM, GA4, dataLayer).

---

## Table des matières

1. [Prérequis](#1-prérequis)
2. [Créer sa clé Google Custom Search API](#2-créer-sa-clé-google-custom-search-api)
3. [Créer son moteur de recherche CSE](#3-créer-son-moteur-de-recherche-cse)
4. [Installer et lancer l'application](#4-installer-et-lancer-lapplication)
5. [Interpréter les scores de prospection](#5-interpréter-les-scores-de-prospection)
6. [Fonctionnalités](#6-fonctionnalités)
7. [Architecture technique](#7-architecture-technique)

---

## 1. Prérequis

### Node.js (obligatoire)

L'application tourne sur Node.js. Pour vérifier s'il est installé, ouvrez un terminal et tapez :

```bash
node --version
```

Si vous obtenez un numéro de version (ex: `v20.11.0`), c'est bon. Sinon, téléchargez-le sur **https://nodejs.org** (choisissez la version LTS).

---

## 2. Créer sa clé Google Custom Search API

> Cette clé permet à l'application de faire des recherches Google automatiquement.

**Étape 1 — Accéder à Google Cloud Console**

Rendez-vous sur : **https://console.developers.google.com**
Connectez-vous avec votre compte Google.

**Étape 2 — Créer un projet**

1. Cliquez sur le menu déroulant en haut (il dit souvent "Sélectionner un projet")
2. Cliquez sur **"Nouveau projet"**
3. Donnez-lui un nom (ex: "TrackHunter") et cliquez sur **Créer**

**Étape 3 — Activer l'API Custom Search**

1. Dans la barre de recherche en haut, tapez **"Custom Search API"**
2. Cliquez sur "Custom Search API" dans les résultats
3. Cliquez sur **"Activer"**

**Étape 4 — Créer la clé API**

1. Dans le menu de gauche, allez dans **"Identifiants"** (ou "Credentials")
2. Cliquez sur **"+ Créer des identifiants"** → **"Clé API"**
3. Une clé API s'affiche (format: `AIzaSy...`). **Copiez-la.**

> **Quota gratuit :** 100 requêtes/jour gratuitement. Au-delà, facturation Google (~$5 pour 1000 req).

---

## 3. Créer son moteur de recherche CSE

> Le CSE (Custom Search Engine) est le "moteur" qui exécute les recherches.

**Étape 1 — Accéder à Programmable Search Engine**

Rendez-vous sur : **https://programmablesearchengine.google.com**

**Étape 2 — Créer un nouveau moteur**

1. Cliquez sur **"Ajouter"** ou **"Get started"**
2. Dans le champ "Sites à rechercher", tapez `*` (astérisque = tout le web)
3. Donnez un nom (ex: "TrackHunter Search")
4. Cliquez sur **"Créer"**

**Étape 3 — Configurer pour chercher sur tout le web**

1. Dans votre moteur créé, cliquez sur **"Modifier le moteur de recherche"**
2. Dans l'onglet **"Bases"**, activez l'option **"Rechercher sur tout le web"**
3. Cliquez sur **"Mettre à jour"**

**Étape 4 — Récupérer l'ID du moteur**

1. Toujours dans les paramètres, cherchez le champ **"ID du moteur de recherche"**
2. Il ressemble à : `017576662512468239146:omuauf2si7e`
3. **Copiez-le.**

---

## 4. Installer et lancer l'application

### Étape 1 — Cloner ou télécharger le projet

```bash
cd ~/Desktop
# Si vous avez Git :
git clone <url-du-projet> trackhunter
cd trackhunter
# Sinon, téléchargez et dézippez le dossier dans ~/Desktop/trackhunter
```

### Étape 2 — Créer le fichier .env

Dans le dossier du projet, créez un fichier nommé `.env` (sans extension) :

```bash
# Sur Mac/Linux :
cp .env.example .env

# Sur Windows (PowerShell) :
Copy-Item .env.example .env
```

Ouvrez ce fichier avec un éditeur de texte (Notepad, VS Code…) et renseignez vos clés :

```
GOOGLE_API_KEY=AIzaSy...votre_vraie_clé...
GOOGLE_CSE_ID=017576662512468239146:votre_vrai_id
PORT=3001
```

### Étape 3 — Installer les dépendances

```bash
npm run install:all
```

Patientez quelques secondes le temps que npm installe tout.

### Étape 4 — Lancer l'application

```bash
npm run dev
```

Deux serveurs démarrent :
- **Backend** : http://localhost:3001 (API Express)
- **Frontend** : http://localhost:5173 (Interface React)

Votre navigateur devrait s'ouvrir automatiquement sur **http://localhost:5173**. Sinon, ouvrez-le manuellement.

---

## 5. Interpréter les scores de prospection

Chaque site analysé reçoit un score de **1 à 5** selon son niveau de tracking :

| Score | Couleur | Signification | Action recommandée |
|-------|---------|---------------|--------------------|
| **5** | 🔴 Rouge | Aucun tracking (pas de GTM, GA4, ni dataLayer) | **Prospect idéal** — proposez une installation complète |
| **4** | 🟠 Orange | GTM présent mais GA4 absent | Audit + configuration GA4 à vendre |
| **3** | 🟡 Jaune | Ancienne GA Universal (UA-) sans GA4 | **Migration GA4** — opportunité forte |
| **2** | 🟢 Vert | GA4 présent mais pas de dataLayer | Optimisation et enrichissement des données |
| **1** | ⚪ Gris | Tracking complet et bien configuré | À écarter de la prospection |

**Conseil d'Adam :** concentrez vos efforts sur les scores 5 et 3. Les score-5 n'ont rien à perdre, les score-3 sont souvent conscients d'avoir du retard technique.

---

## 6. Fonctionnalités

- **Recherche Google automatisée** par niche métier + ville (10 à 50 sites)
- **Analyse de tracking** : détection GTM, GA4, dataLayer, GA Universal, Meta Pixel
- **Score de priorité** calculé automatiquement (1 à 5)
- **Dashboard de prospection** avec filtres (score, statut, niche, ville)
- **Colonnes editables** : statut (À contacter / Contacté / En cours / Signé / Non pertinent) + notes libres
- **Analyse progressive** : les sites apparaissent un à un pendant l'analyse
- **Déduplication** automatique (un même domaine ne peut pas apparaître deux fois)
- **Timeout** de 5 secondes par site (les sites inaccessibles sont marqués, pas bloquants)
- **Export CSV** compatible Excel (avec BOM UTF-8)
- **Persistance** : vos données survivent aux rechargements de page (localStorage)
- **Démo intégrée** : 3 faux prospects pour illustrer l'interface dès le premier lancement

---

## 7. Architecture technique

```
trackhunter/
├── client/              # Application React (Vite + Tailwind)
│   ├── src/
│   │   ├── App.jsx              # Composant racine, état global
│   │   ├── index.css            # Tailwind + variables globales
│   │   └── components/
│   │       ├── SearchPanel.jsx  # Formulaire de recherche + légende
│   │       ├── ProspectTable.jsx# Tableau avec filtres + tri
│   │       ├── ScoreBadge.jsx   # Badge coloré de score
│   │       └── ExportButton.jsx # Export CSV
│   ├── vite.config.js           # Proxy /api → localhost:3001
│   └── tailwind.config.js
│
├── server/              # API Express
│   └── index.js         # Routes /api/search et /api/analyze
│
├── .env                 # Clés API (NE PAS COMMITTER)
├── .env.example         # Template de configuration
└── package.json         # Scripts npm run dev / install:all
```

**Stack :** React 18 · Vite · Tailwind CSS · Express · Node-Fetch · Google Custom Search API

---

*TrackHunter — Construit pour Adam, spécialiste CX & Analytics (GA4, GTM, ContentSquare)*
