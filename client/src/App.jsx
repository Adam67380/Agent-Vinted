import React, { useState, useEffect, useCallback } from 'react';
import SearchPanel from './components/SearchPanel.jsx';
import ProspectTable from './components/ProspectTable.jsx';
import ExportButton from './components/ExportButton.jsx';

const STORAGE_KEY = 'trackhunter_prospects';

// Prospects de démonstration pour illustrer l'interface dès le lancement
const DEMO_PROSPECTS = [
  {
    id: 'demo-1',
    domain: 'cabinet-martin-avocats.fr',
    url: 'https://cabinet-martin-avocats.fr',
    niche: "Cabinets d'avocats",
    city: 'Strasbourg',
    hasGTM: false,
    hasGA4: false,
    hasDataLayer: false,
    hasGAUniversal: false,
    hasMetaPixel: false,
    score: 5,
    status: 'À contacter',
    notes: 'Site refait en 2023, aucun tracking visible',
    accessible: true,
    isDemo: true,
    addedAt: Date.now() - 3000,
  },
  {
    id: 'demo-2',
    domain: 'immobilier-alsace-premium.com',
    url: 'https://immobilier-alsace-premium.com',
    niche: 'Agences immobilières',
    city: 'Strasbourg',
    hasGTM: false,
    hasGA4: false,
    hasDataLayer: false,
    hasGAUniversal: true,
    hasMetaPixel: false,
    score: 3,
    status: 'Contacté',
    notes: 'Encore sur UA- → migration GA4 à proposer',
    accessible: true,
    isDemo: true,
    addedAt: Date.now() - 2000,
  },
  {
    id: 'demo-3',
    domain: 'clinique-dentaire-rhin.fr',
    url: 'https://clinique-dentaire-rhin.fr',
    niche: 'Cliniques & cabinets médicaux / dentaires',
    city: 'Mulhouse',
    hasGTM: true,
    hasGA4: true,
    hasDataLayer: false,
    hasGAUniversal: false,
    hasMetaPixel: true,
    score: 2,
    status: 'À contacter',
    notes: '',
    accessible: true,
    isDemo: true,
    addedAt: Date.now() - 1000,
  },
];

function getDomain(url) {
  try {
    return new URL(url).hostname.replace(/^www\./, '');
  } catch {
    return url;
  }
}

function generateId() {
  return `p_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
}

export default function App() {
  const [prospects, setProspects] = useState(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      return saved ? JSON.parse(saved) : DEMO_PROSPECTS;
    } catch {
      return DEMO_PROSPECTS;
    }
  });

  const [isLoading, setIsLoading] = useState(false);
  const [progress, setProgress] = useState(null);
  const [error, setError] = useState(null);

  // Persistance localStorage
  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(prospects));
    } catch (e) {
      console.warn('localStorage unavailable:', e);
    }
  }, [prospects]);

  const addOrUpdateProspect = useCallback((newProspect) => {
    setProspects((prev) => {
      const exists = prev.find((p) => p.domain === newProspect.domain);
      if (exists) return prev; // Déduplication par domaine
      return [newProspect, ...prev.filter((p) => !p.isDemo)].concat(
        prev.filter((p) => p.isDemo)
      );
    });
  }, []);

  const handleSearch = async ({ niche, city, num }) => {
    setIsLoading(true);
    setError(null);
    setProgress({ step: 'Recherche Google Custom Search…', current: 0, total: 0 });

    try {
      // Étape 1 : récupérer les URLs via Google CSE
      const searchRes = await fetch(
        `/api/search?niche=${encodeURIComponent(niche)}&city=${encodeURIComponent(city)}&num=${num}`
      );
      const searchData = await searchRes.json();

      if (!searchRes.ok || searchData.error) {
        throw new Error(searchData.error || 'Erreur lors de la recherche Google.');
      }

      const results = searchData.results || [];
      if (results.length === 0) {
        setError('Aucun résultat trouvé. Essayez avec une niche ou une ville différente.');
        setIsLoading(false);
        setProgress(null);
        return;
      }

      // Dédupliquer par domaine dès le départ
      const existingDomains = new Set(prospects.map((p) => p.domain));
      const toAnalyze = results.filter(
        (r) => !existingDomains.has(getDomain(r.url))
      );

      setProgress({
        step: `Analyse des sites… (${toAnalyze.length} à analyser)`,
        current: 0,
        total: toAnalyze.length,
      });

      if (toAnalyze.length === 0) {
        setError('Tous ces domaines sont déjà dans votre liste de prospects.');
        setIsLoading(false);
        setProgress(null);
        return;
      }

      // Étape 2 : analyser chaque site progressivement
      for (let i = 0; i < toAnalyze.length; i++) {
        const result = toAnalyze[i];
        const domain = getDomain(result.url);

        setProgress({
          step: `Analyse de ${domain}…`,
          current: i + 1,
          total: toAnalyze.length,
        });

        try {
          const analyzeRes = await fetch('/api/analyze', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url: result.url }),
          });
          const analysisData = await analyzeRes.json();

          const prospect = {
            id: generateId(),
            domain,
            url: result.url,
            niche,
            city,
            hasGTM: analysisData.hasGTM ?? false,
            hasGA4: analysisData.hasGA4 ?? false,
            hasDataLayer: analysisData.hasDataLayer ?? false,
            hasGAUniversal: analysisData.hasGAUniversal ?? false,
            hasMetaPixel: analysisData.hasMetaPixel ?? false,
            score: analysisData.score ?? 5,
            accessible: analysisData.accessible ?? false,
            inaccessibleReason: analysisData.reason ?? null,
            status: 'À contacter',
            notes: '',
            isDemo: false,
            addedAt: Date.now(),
          };

          addOrUpdateProspect(prospect);
        } catch {
          // Si l'analyse échoue pour un site, on l'ajoute comme inaccessible
          addOrUpdateProspect({
            id: generateId(),
            domain,
            url: result.url,
            niche,
            city,
            hasGTM: false,
            hasGA4: false,
            hasDataLayer: false,
            hasGAUniversal: false,
            hasMetaPixel: false,
            score: 5,
            accessible: false,
            inaccessibleReason: 'Erreur réseau',
            status: 'À contacter',
            notes: '',
            isDemo: false,
            addedAt: Date.now(),
          });
        }
      }
    } catch (err) {
      setError(err.message || 'Une erreur inattendue est survenue.');
    } finally {
      setIsLoading(false);
      setProgress(null);
    }
  };

  const handleUpdateProspect = useCallback((id, updates) => {
    setProspects((prev) =>
      prev.map((p) => (p.id === id ? { ...p, ...updates } : p))
    );
  }, []);

  const handleDeleteProspect = useCallback((id) => {
    setProspects((prev) => prev.filter((p) => p.id !== id));
  }, []);

  const handleClearAll = useCallback(() => {
    setProspects([]);
  }, []);

  const realProspectCount = prospects.filter((p) => !p.isDemo).length;
  const totalCount = prospects.length;

  return (
    <div className="min-h-screen bg-background flex flex-col">
      {/* Header */}
      <header className="border-b border-white/5 bg-surface/80 backdrop-blur-sm sticky top-0 z-40">
        <div className="max-w-screen-2xl mx-auto px-6 py-3 flex items-center justify-between">
          <div className="flex items-center gap-3">
            {/* Logo */}
            <div className="w-8 h-8 bg-accent rounded-lg flex items-center justify-center">
              <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                  d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
              </svg>
            </div>
            <div>
              <h1 className="text-lg font-bold text-white tracking-tight leading-none">
                TrackHunter
              </h1>
              <p className="text-[10px] text-muted leading-none mt-0.5">
                Prospection tracking digital
              </p>
            </div>
          </div>

          <div className="flex items-center gap-4">
            {/* Compteur */}
            <div className="flex items-center gap-3 text-sm">
              <div className="text-right">
                <div className="text-white font-semibold leading-none">{totalCount}</div>
                <div className="text-[10px] text-muted leading-none mt-0.5">prospects total</div>
              </div>
              {realProspectCount > 0 && (
                <div className="text-right border-l border-white/10 pl-3">
                  <div className="text-accent font-semibold leading-none">{realProspectCount}</div>
                  <div className="text-[10px] text-muted leading-none mt-0.5">réels</div>
                </div>
              )}
            </div>

            <ExportButton prospects={prospects} />
          </div>
        </div>
      </header>

      {/* Main */}
      <main className="flex-1 max-w-screen-2xl w-full mx-auto px-6 py-6 flex gap-6">
        {/* Panneau de recherche */}
        <SearchPanel onSearch={handleSearch} isLoading={isLoading} progress={progress} />

        {/* Zone principale */}
        <div className="flex-1 flex flex-col gap-4 min-w-0">
          {/* Bannière démo */}
          {prospects.some((p) => p.isDemo) && !isLoading && (
            <div className="flex items-center gap-3 bg-accent/10 border border-accent/20 rounded-xl px-4 py-3">
              <svg className="w-4 h-4 text-accent shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                  d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <p className="text-xs text-accent/80">
                <span className="font-semibold text-accent">Mode démo</span> — Les 3 prospects marqués DÉMO sont fictifs.
                Lancez une recherche réelle pour les remplacer.
              </p>
              <button
                onClick={() => setProspects((prev) => prev.filter((p) => !p.isDemo))}
                className="ml-auto text-xs text-accent/60 hover:text-accent transition-colors whitespace-nowrap"
              >
                Effacer la démo
              </button>
            </div>
          )}

          {/* Message d'erreur */}
          {error && (
            <div className="flex items-start gap-3 bg-danger/10 border border-danger/20 rounded-xl px-4 py-3">
              <svg className="w-4 h-4 text-danger shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                  d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <div className="flex-1 text-xs text-danger/90">
                <span className="font-semibold block mb-0.5">Erreur</span>
                {error}
                {error.toLowerCase().includes('api') && (
                  <p className="mt-1 text-danger/70">
                    Vérifiez que le fichier <code className="font-mono bg-danger/10 px-1 rounded">.env</code> est
                    correctement configuré (voir README).
                  </p>
                )}
              </div>
              <button onClick={() => setError(null)} className="text-danger/60 hover:text-danger transition-colors">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
          )}

          {/* Tableau de prospection */}
          <ProspectTable
            prospects={prospects}
            onUpdateProspect={handleUpdateProspect}
            onDeleteProspect={handleDeleteProspect}
            onClearAll={handleClearAll}
          />
        </div>
      </main>
    </div>
  );
}
