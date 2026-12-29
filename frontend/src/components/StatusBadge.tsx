import React from 'react';
import type { LeadStatus } from '../types';

export function ScoreBadge({ score }: { score: number }) {
  let cls = 'bg-slate-100 text-slate-700 border-slate-200';
  if (score >= 80) {
    cls = 'bg-emerald-50 text-emerald-700 border-emerald-200';
  } else if (score >= 55) {
    cls = 'bg-amber-50 text-amber-700 border-amber-200';
  } else if (score < 40) {
    cls = 'bg-rose-50 text-rose-700 border-rose-200';
  }

  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${cls}`}
    >
      {score}/100
    </span>
  );
}

export const STATUS_COLORS: Record<LeadStatus, string> = {
  new: 'bg-blue-50 text-blue-700 border-blue-200',
  contacted: 'bg-amber-50 text-amber-700 border-amber-200',
  replied: 'bg-purple-50 text-purple-700 border-purple-200',
  qualified: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  rejected: 'bg-slate-100 text-slate-600 border-slate-200',
};
