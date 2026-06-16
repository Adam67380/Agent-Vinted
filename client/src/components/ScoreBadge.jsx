import React from 'react';

const SCORE_CONFIG = {
  5: {
    label: '5',
    bg: 'bg-danger/20',
    text: 'text-danger',
    border: 'border-danger/40',
    tooltip: 'Prospect idéal — aucun tracking configuré',
    dot: 'bg-danger',
  },
  4: {
    label: '4',
    bg: 'bg-orange-500/20',
    text: 'text-orange-400',
    border: 'border-orange-500/40',
    tooltip: 'GTM présent mais sans GA4 — configuration incomplète',
    dot: 'bg-orange-400',
  },
  3: {
    label: '3',
    bg: 'bg-warning/20',
    text: 'text-warning',
    border: 'border-warning/40',
    tooltip: 'GA Universal détecté — migration GA4 à vendre',
    dot: 'bg-warning',
  },
  2: {
    label: '2',
    bg: 'bg-success/20',
    text: 'text-success',
    border: 'border-success/40',
    tooltip: 'GA4 présent mais sans dataLayer — optimisation possible',
    dot: 'bg-success',
  },
  1: {
    label: '1',
    bg: 'bg-muted/20',
    text: 'text-muted',
    border: 'border-muted/40',
    tooltip: 'Tracking complet — prospect à écarter',
    dot: 'bg-muted',
  },
};

export default function ScoreBadge({ score, showTooltip = true }) {
  const config = SCORE_CONFIG[score] || SCORE_CONFIG[1];

  return (
    <div className="relative group inline-flex">
      <span
        className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold border ${config.bg} ${config.text} ${config.border}`}
      >
        <span className={`w-1.5 h-1.5 rounded-full ${config.dot}`} />
        {config.label}
      </span>
      {showTooltip && (
        <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 px-2.5 py-1.5 bg-surface-2 border border-white/10 rounded-lg text-xs text-white whitespace-nowrap opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none z-50 shadow-xl">
          {config.tooltip}
          <div className="absolute top-full left-1/2 -translate-x-1/2 border-4 border-transparent border-t-surface-2" />
        </div>
      )}
    </div>
  );
}

export { SCORE_CONFIG };
