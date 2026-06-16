import React, { useState, useMemo } from 'react';
import ScoreBadge from './ScoreBadge.jsx';

const STATUSES = ['À contacter', 'Contacté', 'En cours', 'Signé', 'Non pertinent'];

const STATUS_COLORS = {
  'À contacter': 'text-accent',
  Contacté: 'text-warning',
  'En cours': 'text-orange-400',
  Signé: 'text-success',
  'Non pertinent': 'text-muted',
};

function CheckIcon({ value }) {
  if (value) {
    return <span className="text-success font-bold">✓</span>;
  }
  return <span className="text-danger/70">✗</span>;
}

function SortIcon({ direction }) {
  if (!direction) return <span className="text-white/20">↕</span>;
  return <span className="text-accent">{direction === 'asc' ? '↑' : '↓'}</span>;
}

export default function ProspectTable({
  prospects,
  onUpdateProspect,
  onDeleteProspect,
  onClearAll,
}) {
  const [filters, setFilters] = useState({
    score: '',
    status: '',
    niche: '',
    city: '',
    search: '',
  });
  const [sortKey, setSortKey] = useState('score');
  const [sortDir, setSortDir] = useState('desc');
  const [editingNotes, setEditingNotes] = useState(null);

  const uniqueNiches = useMemo(
    () => [...new Set(prospects.map((p) => p.niche).filter(Boolean))],
    [prospects]
  );
  const uniqueCities = useMemo(
    () => [...new Set(prospects.map((p) => p.city).filter(Boolean))],
    [prospects]
  );

  const filtered = useMemo(() => {
    let list = [...prospects];
    if (filters.score) list = list.filter((p) => String(p.score) === filters.score);
    if (filters.status) list = list.filter((p) => p.status === filters.status);
    if (filters.niche) list = list.filter((p) => p.niche === filters.niche);
    if (filters.city) list = list.filter((p) => p.city === filters.city);
    if (filters.search) {
      const q = filters.search.toLowerCase();
      list = list.filter(
        (p) =>
          (p.domain || '').toLowerCase().includes(q) ||
          (p.url || '').toLowerCase().includes(q) ||
          (p.niche || '').toLowerCase().includes(q)
      );
    }
    list.sort((a, b) => {
      let av = a[sortKey];
      let bv = b[sortKey];
      if (typeof av === 'boolean') av = av ? 1 : 0;
      if (typeof bv === 'boolean') bv = bv ? 1 : 0;
      if (av < bv) return sortDir === 'asc' ? -1 : 1;
      if (av > bv) return sortDir === 'asc' ? 1 : -1;
      return 0;
    });
    return list;
  }, [prospects, filters, sortKey, sortDir]);

  const handleSort = (key) => {
    if (sortKey === key) {
      setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
    } else {
      setSortKey(key);
      setSortDir('desc');
    }
  };

  const setFilter = (key, value) => setFilters((f) => ({ ...f, [key]: value }));

  const activeFilterCount = Object.values(filters).filter(Boolean).length;

  if (prospects.length === 0) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center text-center py-20 px-8">
        <div className="w-16 h-16 bg-surface-2 rounded-2xl flex items-center justify-center mb-4">
          <svg className="w-8 h-8 text-muted" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
              d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
          </svg>
        </div>
        <h3 className="text-lg font-semibold text-white/80 mb-2">Aucun prospect pour l'instant</h3>
        <p className="text-sm text-muted max-w-sm">
          Saisissez une niche et une ville dans le panneau de gauche, puis lancez une analyse pour
          découvrir des sites sans tracking.
        </p>
      </div>
    );
  }

  return (
    <div className="flex-1 flex flex-col gap-3 min-w-0">
      {/* Barre de filtres */}
      <div className="flex flex-wrap items-center gap-2">
        <div className="relative flex-1 min-w-[180px]">
          <svg className="absolute left-3 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
          <input
            type="text"
            placeholder="Rechercher un domaine…"
            value={filters.search}
            onChange={(e) => setFilter('search', e.target.value)}
            className="input-field text-xs pl-8 py-1.5"
          />
        </div>

        <select
          value={filters.score}
          onChange={(e) => setFilter('score', e.target.value)}
          className="select-field text-xs py-1.5 w-auto"
        >
          <option value="">Tous les scores</option>
          {[5, 4, 3, 2, 1].map((s) => (
            <option key={s} value={s}>Score {s}</option>
          ))}
        </select>

        <select
          value={filters.status}
          onChange={(e) => setFilter('status', e.target.value)}
          className="select-field text-xs py-1.5 w-auto"
        >
          <option value="">Tous les statuts</option>
          {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>

        {uniqueNiches.length > 1 && (
          <select
            value={filters.niche}
            onChange={(e) => setFilter('niche', e.target.value)}
            className="select-field text-xs py-1.5 w-auto max-w-[180px]"
          >
            <option value="">Toutes les niches</option>
            {uniqueNiches.map((n) => <option key={n} value={n}>{n}</option>)}
          </select>
        )}

        {uniqueCities.length > 1 && (
          <select
            value={filters.city}
            onChange={(e) => setFilter('city', e.target.value)}
            className="select-field text-xs py-1.5 w-auto"
          >
            <option value="">Toutes les villes</option>
            {uniqueCities.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        )}

        {activeFilterCount > 0 && (
          <button
            onClick={() => setFilters({ score: '', status: '', niche: '', city: '', search: '' })}
            className="text-xs text-muted hover:text-white transition-colors px-2 py-1.5 rounded border border-white/10 hover:border-white/20"
          >
            Réinitialiser ({activeFilterCount})
          </button>
        )}

        <div className="ml-auto flex items-center gap-2">
          <span className="text-xs text-muted">{filtered.length} / {prospects.length} prospects</span>
          {prospects.length > 0 && (
            <button
              onClick={() => {
                if (window.confirm('Effacer tous les prospects ? Cette action est irréversible.')) {
                  onClearAll();
                }
              }}
              className="text-xs text-danger/60 hover:text-danger transition-colors"
              title="Effacer tout"
            >
              Tout effacer
            </button>
          )}
        </div>
      </div>

      {/* Tableau */}
      <div className="overflow-x-auto rounded-xl border border-white/5">
        <table className="w-full text-sm border-collapse">
          <thead>
            <tr className="bg-surface-2 text-xs text-muted uppercase tracking-wider">
              <th
                className="px-3 py-2.5 text-left cursor-pointer hover:text-white transition-colors whitespace-nowrap"
                onClick={() => handleSort('score')}
              >
                Score <SortIcon direction={sortKey === 'score' ? sortDir : null} />
              </th>
              <th
                className="px-3 py-2.5 text-left cursor-pointer hover:text-white transition-colors whitespace-nowrap"
                onClick={() => handleSort('domain')}
              >
                Domaine <SortIcon direction={sortKey === 'domain' ? sortDir : null} />
              </th>
              <th className="px-3 py-2.5 text-left whitespace-nowrap">Niche / Ville</th>
              <th
                className="px-3 py-2.5 text-center cursor-pointer hover:text-white transition-colors whitespace-nowrap"
                onClick={() => handleSort('hasGTM')}
              >
                GTM <SortIcon direction={sortKey === 'hasGTM' ? sortDir : null} />
              </th>
              <th
                className="px-3 py-2.5 text-center cursor-pointer hover:text-white transition-colors whitespace-nowrap"
                onClick={() => handleSort('hasGA4')}
              >
                GA4 <SortIcon direction={sortKey === 'hasGA4' ? sortDir : null} />
              </th>
              <th
                className="px-3 py-2.5 text-center cursor-pointer hover:text-white transition-colors whitespace-nowrap"
                onClick={() => handleSort('hasDataLayer')}
              >
                dL <SortIcon direction={sortKey === 'hasDataLayer' ? sortDir : null} />
              </th>
              <th className="px-3 py-2.5 text-center whitespace-nowrap">Pixel</th>
              <th className="px-3 py-2.5 text-left whitespace-nowrap">Statut</th>
              <th className="px-3 py-2.5 text-left whitespace-nowrap min-w-[160px]">Notes</th>
              <th className="px-3 py-2.5 text-center whitespace-nowrap">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {filtered.map((prospect) => (
              <ProspectRow
                key={prospect.id}
                prospect={prospect}
                onUpdate={onUpdateProspect}
                onDelete={onDeleteProspect}
                editingNotes={editingNotes}
                setEditingNotes={setEditingNotes}
              />
            ))}
          </tbody>
        </table>

        {filtered.length === 0 && prospects.length > 0 && (
          <div className="text-center py-10 text-muted text-sm bg-surface">
            Aucun résultat pour ces filtres.
          </div>
        )}
      </div>
    </div>
  );
}

function ProspectRow({ prospect, onUpdate, onDelete, editingNotes, setEditingNotes }) {
  const [localNotes, setLocalNotes] = useState(prospect.notes || '');
  const isEditingNotes = editingNotes === prospect.id;

  const handleNotesBlur = () => {
    setEditingNotes(null);
    onUpdate(prospect.id, { notes: localNotes });
  };

  const rowClass = prospect.isDemo
    ? 'bg-surface hover:bg-surface-2/50 transition-colors border-l-2 border-l-accent/30'
    : 'bg-surface hover:bg-surface-2/50 transition-colors';

  return (
    <tr className={rowClass}>
      {/* Score */}
      <td className="px-3 py-2.5">
        <div className="flex items-center gap-1.5">
          <ScoreBadge score={prospect.score} />
          {prospect.isDemo && (
            <span className="text-[10px] text-accent/60 font-mono border border-accent/20 px-1 rounded">
              DÉMO
            </span>
          )}
        </div>
      </td>

      {/* Domaine */}
      <td className="px-3 py-2.5">
        {!prospect.accessible ? (
          <div>
            <span className="font-mono text-xs text-white/70 block">{prospect.domain}</span>
            <span className="text-[10px] text-danger/70">Site inaccessible</span>
          </div>
        ) : (
          <span className="font-mono text-xs text-white/90">{prospect.domain}</span>
        )}
      </td>

      {/* Niche / Ville */}
      <td className="px-3 py-2.5">
        <div className="text-xs text-white/70 leading-tight">
          <div className="truncate max-w-[140px]" title={prospect.niche}>{prospect.niche}</div>
          <div className="text-muted">{prospect.city}</div>
        </div>
      </td>

      {/* GTM */}
      <td className="px-3 py-2.5 text-center">
        <CheckIcon value={prospect.hasGTM} />
      </td>

      {/* GA4 */}
      <td className="px-3 py-2.5 text-center">
        <CheckIcon value={prospect.hasGA4} />
      </td>

      {/* dataLayer */}
      <td className="px-3 py-2.5 text-center">
        <CheckIcon value={prospect.hasDataLayer} />
      </td>

      {/* Meta Pixel */}
      <td className="px-3 py-2.5 text-center">
        <CheckIcon value={prospect.hasMetaPixel} />
      </td>

      {/* Statut */}
      <td className="px-3 py-2.5">
        <select
          value={prospect.status || 'À contacter'}
          onChange={(e) => onUpdate(prospect.id, { status: e.target.value })}
          className={`bg-transparent border-0 text-xs font-medium cursor-pointer focus:outline-none ${STATUS_COLORS[prospect.status] || 'text-accent'}`}
        >
          {STATUSES.map((s) => (
            <option key={s} value={s} className="bg-surface-2 text-white">
              {s}
            </option>
          ))}
        </select>
      </td>

      {/* Notes */}
      <td className="px-3 py-2.5 min-w-[160px]">
        {isEditingNotes ? (
          <input
            autoFocus
            type="text"
            value={localNotes}
            onChange={(e) => setLocalNotes(e.target.value)}
            onBlur={handleNotesBlur}
            onKeyDown={(e) => e.key === 'Enter' && handleNotesBlur()}
            className="bg-surface-2 border border-accent/40 text-xs text-white px-2 py-1 rounded w-full focus:outline-none"
            placeholder="Ajouter une note…"
          />
        ) : (
          <button
            onClick={() => {
              setLocalNotes(prospect.notes || '');
              setEditingNotes(prospect.id);
            }}
            className="text-xs text-left w-full text-muted hover:text-white transition-colors truncate block max-w-[160px]"
            title={prospect.notes || 'Cliquer pour ajouter une note'}
          >
            {prospect.notes || <span className="italic text-white/20">Note…</span>}
          </button>
        )}
      </td>

      {/* Actions */}
      <td className="px-3 py-2.5">
        <div className="flex items-center gap-1.5 justify-center">
          <a
            href={prospect.url}
            target="_blank"
            rel="noopener noreferrer"
            className="p-1.5 rounded-lg bg-surface-2 hover:bg-accent/20 text-muted hover:text-accent transition-colors"
            title="Ouvrir le site"
          >
            <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
            </svg>
          </a>
          <button
            onClick={() => onDelete(prospect.id)}
            className="p-1.5 rounded-lg bg-surface-2 hover:bg-danger/20 text-muted hover:text-danger transition-colors"
            title="Supprimer"
          >
            <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
            </svg>
          </button>
        </div>
      </td>
    </tr>
  );
}
