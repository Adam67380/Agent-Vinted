import React, { useState } from 'react';

const NICHES = [
  "Cabinets d'avocats",
  'Cabinets comptables / experts-comptables',
  'Agences immobilières',
  'Cliniques & cabinets médicaux / dentaires',
  'Architectes & bureaux d\'études',
  'Artisans du bâtiment (électriciens, plombiers)',
  'Hôtels & restaurants indépendants',
  'Notaires',
  'Kinésithérapeutes & ostéopathes',
  'Auto-écoles',
];

export default function SearchPanel({ onSearch, isLoading, progress }) {
  const [niche, setNiche] = useState(NICHES[0]);
  const [customNiche, setCustomNiche] = useState('');
  const [useCustomNiche, setUseCustomNiche] = useState(false);
  const [city, setCity] = useState('');
  const [num, setNum] = useState(10);

  const handleSubmit = (e) => {
    e.preventDefault();
    const selectedNiche = useCustomNiche ? customNiche.trim() : niche;
    if (!selectedNiche || !city.trim()) return;
    onSearch({ niche: selectedNiche, city: city.trim(), num });
  };

  const isDisabled = isLoading || (!useCustomNiche ? !niche : !customNiche.trim()) || !city.trim();

  return (
    <aside className="w-72 shrink-0 flex flex-col gap-4">
      <div className="card flex flex-col gap-4">
        <div className="flex items-center gap-2 mb-1">
          <div className="w-2 h-2 rounded-full bg-accent" />
          <h2 className="text-sm font-semibold text-white/80 uppercase tracking-wider">
            Nouvelle recherche
          </h2>
        </div>

        <form onSubmit={handleSubmit} className="flex flex-col gap-3">
          {/* Niche */}
          <div>
            <label className="text-xs font-medium text-muted mb-1.5 block">
              Niche métier
            </label>
            {!useCustomNiche ? (
              <select
                value={niche}
                onChange={(e) => setNiche(e.target.value)}
                className="select-field text-sm"
                disabled={isLoading}
              >
                {NICHES.map((n) => (
                  <option key={n} value={n}>
                    {n}
                  </option>
                ))}
              </select>
            ) : (
              <input
                type="text"
                value={customNiche}
                onChange={(e) => setCustomNiche(e.target.value)}
                placeholder="Ex: dentistes"
                className="input-field text-sm"
                disabled={isLoading}
              />
            )}
            <button
              type="button"
              onClick={() => setUseCustomNiche((v) => !v)}
              className="mt-1.5 text-xs text-accent hover:text-accent-hover transition-colors"
              disabled={isLoading}
            >
              {useCustomNiche ? '← Choisir dans la liste' : '+ Niche personnalisée'}
            </button>
          </div>

          {/* Ville */}
          <div>
            <label className="text-xs font-medium text-muted mb-1.5 block">
              Ville / Région
            </label>
            <input
              type="text"
              value={city}
              onChange={(e) => setCity(e.target.value)}
              placeholder="Ex: Strasbourg, Alsace…"
              className="input-field text-sm"
              disabled={isLoading}
            />
          </div>

          {/* Nombre de résultats */}
          <div>
            <label className="text-xs font-medium text-muted mb-1.5 flex justify-between">
              <span>Nombre de sites</span>
              <span className="text-accent font-semibold">{num}</span>
            </label>
            <input
              type="range"
              min={10}
              max={50}
              step={10}
              value={num}
              onChange={(e) => setNum(Number(e.target.value))}
              disabled={isLoading}
              className="w-full accent-accent cursor-pointer"
            />
            <div className="flex justify-between text-xs text-muted mt-0.5">
              <span>10</span>
              <span>20</span>
              <span>30</span>
              <span>40</span>
              <span>50</span>
            </div>
          </div>

          <button type="submit" disabled={isDisabled} className="btn-primary mt-1 justify-center">
            {isLoading ? (
              <>
                <svg className="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                </svg>
                Analyse en cours…
              </>
            ) : (
              <>
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
                </svg>
                Lancer l'analyse
              </>
            )}
          </button>
        </form>
      </div>

      {/* Progression */}
      {isLoading && progress && (
        <div className="card flex flex-col gap-3">
          <div className="flex items-center gap-2">
            <div className="w-2 h-2 rounded-full bg-warning animate-pulse" />
            <span className="text-xs font-medium text-white/80">{progress.step}</span>
          </div>
          {progress.total > 0 && (
            <>
              <div className="w-full bg-surface-2 rounded-full h-1.5">
                <div
                  className="bg-accent h-1.5 rounded-full transition-all duration-300"
                  style={{ width: `${(progress.current / progress.total) * 100}%` }}
                />
              </div>
              <p className="text-xs text-muted text-right">
                {progress.current} / {progress.total} sites
              </p>
            </>
          )}
        </div>
      )}

      {/* Légende scores */}
      <div className="card flex flex-col gap-2">
        <h3 className="text-xs font-semibold text-white/60 uppercase tracking-wider mb-1">
          Grille de scores
        </h3>
        {[
          { score: 5, label: 'Aucun tracking', color: 'text-danger' },
          { score: 4, label: 'GTM sans GA4', color: 'text-orange-400' },
          { score: 3, label: 'Migration GA → GA4', color: 'text-warning' },
          { score: 2, label: 'GA4 sans dataLayer', color: 'text-success' },
          { score: 1, label: 'Tracking complet', color: 'text-muted' },
        ].map(({ score, label, color }) => (
          <div key={score} className="flex items-center gap-2 text-xs">
            <span className={`font-bold w-4 text-center ${color}`}>{score}</span>
            <span className="text-white/60">{label}</span>
          </div>
        ))}
      </div>
    </aside>
  );
}
