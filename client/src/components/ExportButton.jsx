import React from 'react';

function escapeCsv(value) {
  if (value === null || value === undefined) return '';
  const str = String(value);
  if (str.includes(',') || str.includes('"') || str.includes('\n')) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

export default function ExportButton({ prospects }) {
  const handleExport = () => {
    if (!prospects || prospects.length === 0) return;

    const headers = [
      'Score',
      'Domaine',
      'URL',
      'Niche',
      'Ville',
      'GTM',
      'GA4',
      'dataLayer',
      'GA Universal',
      'Meta Pixel',
      'Statut',
      'Notes',
      'Accessible',
    ];

    const rows = prospects.map((p) => [
      p.score ?? '',
      p.domain ?? '',
      p.url ?? '',
      p.niche ?? '',
      p.city ?? '',
      p.hasGTM ? 'Oui' : 'Non',
      p.hasGA4 ? 'Oui' : 'Non',
      p.hasDataLayer ? 'Oui' : 'Non',
      p.hasGAUniversal ? 'Oui' : 'Non',
      p.hasMetaPixel ? 'Oui' : 'Non',
      p.status ?? 'À contacter',
      p.notes ?? '',
      p.accessible ? 'Oui' : 'Non',
    ]);

    const csvContent = [headers, ...rows]
      .map((row) => row.map(escapeCsv).join(','))
      .join('\n');

    const bom = '﻿'; // BOM UTF-8 pour Excel
    const blob = new Blob([bom + csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);

    const date = new Date().toISOString().split('T')[0];
    const a = document.createElement('a');
    a.href = url;
    a.download = `trackhunter-prospects-${date}.csv`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const count = prospects?.length ?? 0;

  return (
    <button
      onClick={handleExport}
      disabled={count === 0}
      className="btn-secondary text-sm"
      title={count === 0 ? 'Aucun prospect à exporter' : `Exporter ${count} prospect(s) en CSV`}
    >
      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={2}
          d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"
        />
      </svg>
      Exporter CSV
      {count > 0 && (
        <span className="ml-1 bg-accent/30 text-accent text-xs px-1.5 py-0.5 rounded-full">
          {count}
        </span>
      )}
    </button>
  );
}
