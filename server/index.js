require('dotenv').config({ path: '../.env' });
const express = require('express');
const cors = require('cors');
const fetch = require('node-fetch');

const app = express();
app.use(cors());
app.use(express.json());

const PORT = process.env.PORT || 3001;
const GOOGLE_API_KEY = process.env.GOOGLE_API_KEY;
const GOOGLE_CSE_ID = process.env.GOOGLE_CSE_ID;

// GET /api/search?niche=cabinet+avocat&city=Strasbourg&num=10
app.get('/api/search', async (req, res) => {
  const { niche, city, num = 10 } = req.query;

  if (!GOOGLE_API_KEY || GOOGLE_API_KEY === 'ta_cle_ici') {
    return res.status(500).json({
      error: 'Clé API Google manquante. Veuillez configurer le fichier .env (voir README).',
    });
  }
  if (!GOOGLE_CSE_ID || GOOGLE_CSE_ID === 'ton_moteur_ici') {
    return res.status(500).json({
      error: 'ID moteur de recherche Google manquant. Veuillez configurer le fichier .env (voir README).',
    });
  }
  if (!niche || !city) {
    return res.status(400).json({ error: 'Les paramètres niche et city sont requis.' });
  }

  // Google CSE retourne max 10 résultats par requête
  // Pour obtenir plus, on chaîne plusieurs requêtes avec start=
  const totalNum = Math.min(Math.max(parseInt(num), 1), 50);
  const query = `${niche} ${city}`;
  const allResults = [];

  try {
    // Google CSE: max 10 par requête, start commence à 1
    const requestsNeeded = Math.ceil(totalNum / 10);
    for (let i = 0; i < requestsNeeded; i++) {
      const startIndex = i * 10 + 1;
      const numForThisRequest = Math.min(10, totalNum - i * 10);
      const url = `https://www.googleapis.com/customsearch/v1?key=${GOOGLE_API_KEY}&cx=${GOOGLE_CSE_ID}&q=${encodeURIComponent(query)}&num=${numForThisRequest}&start=${startIndex}`;

      const response = await fetch(url);
      const data = await response.json();

      if (data.error) {
        return res.status(400).json({ error: `Erreur API Google: ${data.error.message}` });
      }

      const items = (data.items || []).map((item) => ({
        title: item.title,
        url: item.link,
        displayLink: item.displayLink,
        snippet: item.snippet,
      }));

      allResults.push(...items);

      // Si Google retourne moins de résultats que demandé, pas la peine de continuer
      if (!data.items || data.items.length < numForThisRequest) break;
    }

    res.json({ results: allResults });
  } catch (error) {
    res.status(500).json({ error: `Impossible de récupérer les résultats: ${error.message}` });
  }
});

// POST /api/analyze { url: "https://..." }
app.post('/api/analyze', async (req, res) => {
  const { url } = req.body;

  if (!url) {
    return res.status(400).json({ error: 'URL requise.' });
  }

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 5000);

  try {
    const response = await fetch(url, {
      signal: controller.signal,
      headers: {
        'User-Agent':
          'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        Accept: 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'fr-FR,fr;q=0.9,en;q=0.8',
      },
      redirect: 'follow',
    });

    clearTimeout(timeoutId);
    const html = await response.text();
    const analysis = analyzeHTML(html, url);
    res.json(analysis);
  } catch (error) {
    clearTimeout(timeoutId);
    if (error.name === 'AbortError') {
      res.json({ accessible: false, reason: 'timeout', url });
    } else {
      res.json({ accessible: false, reason: error.message, url });
    }
  }
});

function analyzeHTML(html, url) {
  // GTM: script tag ou noscript avec googletagmanager ou ID GTM-XXXXX
  const hasGTM =
    /googletagmanager\.com\/gtm\.js/i.test(html) ||
    /GTM-[A-Z0-9]{4,}/i.test(html);

  // GA4: gtag config avec G- ou script gtag.js avec id=G-
  const hasGA4 =
    /gtag\s*\(\s*['"]config['"]\s*,\s*['"]G-[A-Z0-9]+['"]/i.test(html) ||
    /googletagmanager\.com\/gtag\/js\?id=G-[A-Z0-9]+/i.test(html) ||
    /"G-[A-Z0-9]+"/.test(html);

  // dataLayer: initialisation ou push
  const hasDataLayer =
    /window\.dataLayer\s*=/i.test(html) ||
    /dataLayer\.push\s*\(/i.test(html) ||
    /var\s+dataLayer\s*=/i.test(html) ||
    /const\s+dataLayer\s*=/i.test(html);

  // GA Universal (UA-): signal de retard technologique
  const hasGAUniversal = /UA-\d{4,10}-\d{1,4}/i.test(html);

  // Meta Pixel
  const hasMetaPixel =
    /connect\.facebook\.net\/[a-z_]+\/fbevents\.js/i.test(html) ||
    /fbq\s*\(\s*['"]init['"]/i.test(html);

  // Score de priorité
  let score;
  if (!hasGTM && !hasGA4 && !hasDataLayer) {
    score = 5; // Prospect idéal — tout est à faire
  } else if (hasGTM && !hasGA4) {
    score = 4; // GTM sans GA4 — configuration incomplète
  } else if (hasGAUniversal && !hasGA4) {
    score = 3; // GA Universal sans GA4 — migration à vendre
  } else if (hasGA4 && !hasDataLayer) {
    score = 2; // GA4 sans dataLayer — optimisation possible
  } else {
    score = 1; // Tout en place — à écarter
  }

  return {
    accessible: true,
    url,
    hasGTM,
    hasGA4,
    hasDataLayer,
    hasGAUniversal,
    hasMetaPixel,
    score,
  };
}

app.listen(PORT, () => {
  console.log(`\n🎯 TrackHunter server démarré sur http://localhost:${PORT}`);
  if (!GOOGLE_API_KEY || GOOGLE_API_KEY === 'ta_cle_ici') {
    console.warn('⚠️  GOOGLE_API_KEY non configuré — configurez le fichier .env');
  }
  if (!GOOGLE_CSE_ID || GOOGLE_CSE_ID === 'ton_moteur_ici') {
    console.warn('⚠️  GOOGLE_CSE_ID non configuré — configurez le fichier .env');
  }
});
