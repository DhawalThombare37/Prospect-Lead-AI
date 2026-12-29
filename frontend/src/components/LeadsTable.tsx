import React from 'react';
import { ArrowUpDown, Download, ExternalLink, Trash2, Upload } from 'lucide-react';
import type { Lead, LeadStatus } from '../types';
import { ScoreBadge, STATUS_COLORS } from './StatusBadge';

interface Props {
  leads: Lead[];
  selectedIds: number[];
  onToggleSelect: (id: number) => void;
  onToggleSelectAll: () => void;
  onSelectLead: (lead: Lead) => void;
  onStatusChange: (leadId: number, status: LeadStatus) => void;
  onBulkStatusChange: (status: LeadStatus) => void;
  onDeleteSelected: () => void;
  deleting: boolean;
  sort: string;
  onSortChange: (sort: string) => void;
  onExport: (format: 'csv' | 'xlsx') => void;
  onOpenImport: () => void;
}

const STATUSES: LeadStatus[] = ['new', 'contacted', 'replied', 'qualified', 'rejected'];

export function LeadsTable({
  leads,
  selectedIds,
  onToggleSelect,
  onToggleSelectAll,
  onSelectLead,
  onStatusChange,
  onBulkStatusChange,
  onDeleteSelected,
  deleting,
  sort,
  onSortChange,
  onExport,
  onOpenImport,
}: Props) {
  const allSelected = leads.length > 0 && selectedIds.length === leads.length;

  return (
    <div className="surface-card overflow-hidden">
      {/* Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 px-4 py-4">
        <div className="flex flex-wrap items-center gap-2">
          {selectedIds.length > 0 ? (
            <>
              <span className="text-xs font-semibold text-indigo-700">
                {selectedIds.length} selected
              </span>
              <select
                aria-label="Bulk status update"
                defaultValue=""
                onChange={(e) => {
                  if (e.target.value) {
                    onBulkStatusChange(e.target.value as LeadStatus);
                    e.target.value = '';
                  }
                }}
                className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-medium"
              >
                <option value="" disabled>
                  Bulk set status...
                </option>
                {STATUSES.map((st) => (
                  <option key={st} value={st}>
                    Mark {st}
                  </option>
                ))}
              </select>
              <button
                type="button"
                onClick={onDeleteSelected}
                disabled={deleting}
                className="inline-flex items-center gap-1.5 rounded-xl border border-rose-200 px-3 py-2 text-xs font-semibold text-rose-700 hover:bg-rose-50 disabled:opacity-50"
              >
                <Trash2 className="h-3.5 w-3.5" />
                Delete selected
              </button>
            </>
          ) : (
            <span className="text-xs text-slate-500">
              Click any lead row to inspect AI score reason, opener, and notes
            </span>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={onOpenImport}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <Upload className="h-3.5 w-3.5" />
            Import CSV
          </button>
          <button
            onClick={() => onExport('csv')}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <Download className="h-3.5 w-3.5" />
            Export CSV
          </button>
          <button
            onClick={() => onExport('xlsx')}
            className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white shadow-sm shadow-indigo-600/20 hover:bg-indigo-700"
          >
            <Download className="h-3.5 w-3.5" />
            Export XLSX
          </button>
        </div>
      </div>

      {/* Responsive Table */}
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-slate-100 text-left text-sm">
          <thead className="bg-slate-50/80 text-[11px] font-semibold uppercase tracking-[0.12em] text-slate-500">
            <tr>
              <th className="px-4 py-3">
                <input
                  type="checkbox"
                  aria-label="Select all leads"
                  checked={allSelected}
                  onChange={onToggleSelectAll}
                  className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                />
              </th>
              <th className="px-4 py-3">
                <button
                  type="button"
                  onClick={() =>
                    onSortChange(sort === 'name_asc' ? 'score_desc' : 'name_asc')
                  }
                  className="inline-flex items-center gap-1 hover:text-slate-900"
                >
                  Lead
                  <ArrowUpDown className="h-3 w-3" />
                </button>
              </th>
              <th className="px-4 py-3">
                <button
                  type="button"
                  onClick={() =>
                    onSortChange(sort === 'company_asc' ? 'score_desc' : 'company_asc')
                  }
                  className="inline-flex items-center gap-1 hover:text-slate-900"
                >
                  Company
                  <ArrowUpDown className="h-3 w-3" />
                </button>
              </th>
              <th className="px-4 py-3">Location</th>
              <th className="px-4 py-3">
                <button
                  type="button"
                  onClick={() =>
                    onSortChange(sort === 'score_desc' ? 'score_asc' : 'score_desc')
                  }
                  className="inline-flex items-center gap-1 hover:text-slate-900"
                >
                  Score
                  <ArrowUpDown className="h-3 w-3" />
                </button>
              </th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Source</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 bg-white">
            {leads.map((lead) => (
              <tr
                key={lead.id}
                onClick={() => onSelectLead(lead)}
                className="cursor-pointer transition-colors hover:bg-indigo-50/40"
              >
                <td
                  className="px-4 py-3"
                  onClick={(e) => e.stopPropagation()}
                >
                  <input
                    type="checkbox"
                    aria-label={`Select ${lead.full_name}`}
                    checked={selectedIds.includes(lead.id)}
                    onChange={() => onToggleSelect(lead.id)}
                    className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                  />
                </td>
                <td className="px-4 py-3">
                  <div className="flex items-center gap-1.5 font-medium text-slate-900">
                    <span>{lead.full_name}</span>
                    {lead.linkedin_url && (
                      <a
                        href={lead.linkedin_url}
                        target="_blank"
                        rel="noreferrer"
                        onClick={(e) => e.stopPropagation()}
                        className="text-slate-400 hover:text-indigo-600"
                        title="Open profile URL"
                      >
                        <ExternalLink className="h-3.5 w-3.5" />
                      </a>
                    )}
                  </div>
                  <div className="text-xs text-slate-500">
                    {lead.job_title || 'Role not specified'}
                  </div>
                </td>
                <td className="px-4 py-3">
                  <div className="font-medium text-slate-800">
                    {lead.company || '—'}
                  </div>
                  <div className="text-xs text-slate-500">
                    {[lead.industry, lead.company_size].filter(Boolean).join(' • ') || '—'}
                  </div>
                </td>
                <td className="px-4 py-3 text-xs text-slate-600">
                  {lead.location || '—'}
                </td>
                <td className="px-4 py-3">
                  <ScoreBadge score={lead.score} />
                </td>
                <td
                  className="px-4 py-3"
                  onClick={(e) => e.stopPropagation()}
                >
                  <select
                    aria-label={`Status for ${lead.full_name}`}
                    value={lead.status}
                    onChange={(e) =>
                      onStatusChange(lead.id, e.target.value as LeadStatus)
                    }
                    className={`rounded-full border px-2.5 py-1.5 text-xs font-medium capitalize focus:outline-none ${
                      STATUS_COLORS[lead.status]
                    }`}
                  >
                    {STATUSES.map((st) => (
                      <option key={st} value={st}>
                        {st}
                      </option>
                    ))}
                  </select>
                </td>
                <td className="px-4 py-3">
                  <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-600">
                    {lead.source}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
