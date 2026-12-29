import React from 'react';
import { AlertTriangle, SlidersHorizontal } from 'lucide-react';
import type { SearchFilters } from '../types';

interface Props {
  filters: SearchFilters;
  clarifyingQuestions: string[];
  onChange: (updated: SearchFilters) => void;
}

function listToCsv(items: string[]): string {
  return items.join(', ');
}

function csvToList(value: string): string[] {
  return value
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean);
}

export function FilterPreviewEditor({
  filters,
  clarifyingQuestions,
  onChange,
}: Props) {
  const updateListField = (
    key:
      | 'job_titles'
      | 'seniority'
      | 'industries'
      | 'locations'
      | 'keywords'
      | 'exclude_keywords',
    raw: string
  ) => {
    onChange({ ...filters, [key]: csvToList(raw) });
  };

  return (
    <div className="surface-card p-5 sm:p-6">
      <div className="mb-4 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <SlidersHorizontal className="h-4 w-4 text-indigo-600" />
          <h3 className="text-base font-semibold text-slate-950">
            Parsed Filters Preview (Editable)
          </h3>
        </div>
        <span className="text-xs text-slate-500">
          Comma-separate multiple values
        </span>
      </div>

      {clarifyingQuestions.length > 0 && (
        <div className="mb-4 rounded-lg border border-amber-200 bg-amber-50 p-3.5 text-sm text-amber-900">
          <div className="flex items-center gap-2 font-semibold">
            <AlertTriangle className="h-4 w-4 text-amber-600" />
            Your query looks slightly broad — clarify or edit the filters below:
          </div>
          <ul className="mt-1.5 list-disc space-y-1 pl-5 text-xs">
            {clarifyingQuestions.map((q, idx) => (
              <li key={idx}>{q}</li>
            ))}
          </ul>
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <label className="block">
          <span className="text-xs font-medium text-slate-600">Job Titles</span>
          <input
            type="text"
            aria-label="Job Titles"
            value={listToCsv(filters.job_titles)}
            onChange={(e) => updateListField('job_titles', e.target.value)}
            placeholder="CTO, VP Engineering"
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none"
          />
        </label>

        <label className="block">
          <span className="text-xs font-medium text-slate-600">Seniority</span>
          <input
            type="text"
            aria-label="Seniority"
            value={listToCsv(filters.seniority)}
            onChange={(e) => updateListField('seniority', e.target.value)}
            placeholder="C-Level, VP, Founder"
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none"
          />
        </label>

        <label className="block">
          <span className="text-xs font-medium text-slate-600">Industries</span>
          <input
            type="text"
            aria-label="Industries"
            value={listToCsv(filters.industries)}
            onChange={(e) => updateListField('industries', e.target.value)}
            placeholder="SaaS, FinTech"
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none"
          />
        </label>

        <label className="block">
          <span className="text-xs font-medium text-slate-600">Locations</span>
          <input
            type="text"
            aria-label="Locations"
            value={listToCsv(filters.locations)}
            onChange={(e) => updateListField('locations', e.target.value)}
            placeholder="Pune, Bengaluru"
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none"
          />
        </label>

        <div className="grid grid-cols-2 gap-2">
          <label className="block">
            <span className="text-xs font-medium text-slate-600">Min Employees</span>
            <input
              type="number"
              aria-label="Min Employees"
              min={1}
              value={filters.company_size_min ?? ''}
              onChange={(e) =>
                onChange({
                  ...filters,
                  company_size_min: e.target.value ? Number(e.target.value) : null,
                })
              }
              placeholder="50"
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </label>
          <label className="block">
            <span className="text-xs font-medium text-slate-600">Max Employees</span>
            <input
              type="number"
              aria-label="Max Employees"
              min={1}
              value={filters.company_size_max ?? ''}
              onChange={(e) =>
                onChange({
                  ...filters,
                  company_size_max: e.target.value ? Number(e.target.value) : null,
                })
              }
              placeholder="200"
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </label>
        </div>

        <label className="block">
          <span className="text-xs font-medium text-slate-600">Keywords</span>
          <input
            type="text"
            aria-label="Keywords"
            value={listToCsv(filters.keywords)}
            onChange={(e) => updateListField('keywords', e.target.value)}
            placeholder="startup, B2B"
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none"
          />
        </label>

        <label className="block sm:col-span-2 lg:col-span-3">
          <span className="text-xs font-medium text-slate-600">Exclude Keywords</span>
          <input
            type="text"
            aria-label="Exclude Keywords"
            value={listToCsv(filters.exclude_keywords)}
            onChange={(e) => updateListField('exclude_keywords', e.target.value)}
            placeholder="agency, intern, freelance"
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none"
          />
        </label>
      </div>
    </div>
  );
}
