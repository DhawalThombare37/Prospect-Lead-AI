import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useSearchParams } from 'react-router-dom';
import { Search, Trash2, Users } from 'lucide-react';
import {
  addLeadNote,
  bulkUpdateLeadStatus,
  deleteAllLeads,
  deleteLead,
  deleteLeadNote,
  deleteSelectedLeads,
  exportLeadsFile,
  fetchLeadDetail,
  fetchLeads,
  fetchLeadSources,
  updateLeadStatus,
} from '../api/leads';
import { CsvImportModal } from '../components/CsvImportModal';
import { LeadDetailDrawer } from '../components/LeadDetailDrawer';
import { LeadsTable } from '../components/LeadsTable';
import type { Lead, LeadStatus } from '../types';

type LeadDeleteRequest =
  | { kind: 'one'; leadId: number }
  | { kind: 'selected'; leadIds: number[] }
  | { kind: 'all' };

export function LeadsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const jobIdParam = searchParams.get('jobId');
  const queryClient = useQueryClient();

  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<LeadStatus | ''>('');
  const [sourceFilter, setSourceFilter] = useState('');
  const [minScore, setMinScore] = useState<number | ''>('');
  const [sort, setSort] = useState('score_desc');
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [activeLeadId, setActiveLeadId] = useState<number | null>(null);
  const [importModalOpen, setImportModalOpen] = useState(false);
  const [deleteMessage, setDeleteMessage] = useState<string | null>(null);

  const queryParams = {
    page,
    page_size: 20,
    status: statusFilter,
    source: sourceFilter,
    min_score: minScore,
    search,
    search_job_id: jobIdParam ? Number(jobIdParam) : undefined,
    sort,
  };

  const { data, isLoading, isError } = useQuery({
    queryKey: ['leads', queryParams],
    queryFn: () => fetchLeads(queryParams),
  });

  const { data: leadSources = [] } = useQuery({
    queryKey: ['leadSources'],
    queryFn: fetchLeadSources,
  });
  const sourceOptions =
    sourceFilter && !leadSources.includes(sourceFilter)
      ? [...leadSources, sourceFilter]
      : leadSources;

  const { data: leadDetail, isLoading: detailLoading } = useQuery({
    queryKey: ['leadDetail', activeLeadId],
    queryFn: () => fetchLeadDetail(activeLeadId!),
    enabled: activeLeadId !== null,
  });

  const deleteLeadsMutation = useMutation({
    mutationFn: async (request: LeadDeleteRequest) => {
      if (request.kind === 'one') {
        await deleteLead(request.leadId);
        return { deleted: 1 };
      }
      return request.kind === 'all'
        ? deleteAllLeads()
        : deleteSelectedLeads(request.leadIds);
    },
    onSuccess: async ({ deleted }) => {
      setDeleteMessage(
        `Deleted ${deleted} lead${deleted === 1 ? '' : 's'}. Deleted leads are not added to the suppression list.`
      );
      setSelectedIds([]);
      setActiveLeadId(null);
      await queryClient.invalidateQueries({ queryKey: ['leads'] });
      await queryClient.invalidateQueries({ queryKey: ['leadSources'] });
      await queryClient.invalidateQueries({ queryKey: ['leadDetail'] });
    },
  });

  const refreshLeads = () => {
    queryClient.invalidateQueries({ queryKey: ['leads'] });
    queryClient.invalidateQueries({ queryKey: ['leadSources'] });
    if (activeLeadId) {
      queryClient.invalidateQueries({ queryKey: ['leadDetail', activeLeadId] });
    }
  };

  const handleToggleSelect = (id: number) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const handleToggleSelectAll = () => {
    if (!data?.items.length) return;
    if (selectedIds.length === data.items.length) {
      setSelectedIds([]);
    } else {
      setSelectedIds(data.items.map((l) => l.id));
    }
  };

  const handleStatusChange = async (leadId: number, status: LeadStatus) => {
    await updateLeadStatus(leadId, status);
    refreshLeads();
  };

  const handleBulkStatus = async (status: LeadStatus) => {
    if (!selectedIds.length) return;
    await bulkUpdateLeadStatus(selectedIds, status);
    setSelectedIds([]);
    refreshLeads();
  };

  const handleAddNote = async (leadId: number, note: string) => {
    await addLeadNote(leadId, note);
    refreshLeads();
  };

  const handleDeleteNote = async (leadId: number, noteId: number) => {
    await deleteLeadNote(leadId, noteId);
    await queryClient.invalidateQueries({ queryKey: ['leadDetail', leadId] });
  };

  const handleDeleteLead = async (leadId: number) => {
    if (
      !window.confirm(
        'Permanently delete this lead? It will not be added to the suppression list and may appear again in future searches.'
      )
    ) {
      return;
    }
    setDeleteMessage(null);
    deleteLeadsMutation.mutate({ kind: 'one', leadId });
  };

  const handleDeleteSelected = () => {
    if (!selectedIds.length) return;
    if (
      !window.confirm(
        `Permanently delete the ${selectedIds.length} selected lead(s)? They will not be added to the suppression list and may appear again in future searches.`
      )
    ) {
      return;
    }
    setDeleteMessage(null);
    deleteLeadsMutation.mutate({ kind: 'selected', leadIds: selectedIds });
  };

  const handleDeleteAll = () => {
    if (
      !window.confirm(
        'Permanently delete ALL saved leads in your account, not just the current page or filters? They will not be added to the suppression list and may appear again in future searches.'
      )
    ) {
      return;
    }
    setDeleteMessage(null);
    deleteLeadsMutation.mutate({ kind: 'all' });
  };

  return (
    <div className="space-y-7">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-indigo-600">
            Your pipeline
          </p>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight text-slate-950">Leads</h1>
          <p className="mt-1 text-sm text-slate-600">
            {data
              ? `${data.total} unique leads matching the current filters`
              : 'Manage, score, and export your leads'}
          </p>
        </div>

        {deleteLeadsMutation.isError && (
          <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
            Could not delete the lead(s). Please try again.
          </p>
        )}
        {deleteMessage && (
          <p role="status" className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">
            {deleteMessage}
          </p>
        )}

        <button
          type="button"
          onClick={handleDeleteAll}
          disabled={deleteLeadsMutation.isPending}
          className="inline-flex min-h-10 items-center gap-1.5 rounded-xl border border-rose-200 bg-white px-3.5 py-2 text-xs font-semibold text-rose-700 shadow-sm hover:bg-rose-50 disabled:opacity-50"
        >
          <Trash2 className="h-3.5 w-3.5" />
          Delete all saved leads
        </button>

        {jobIdParam && (
          <button
            onClick={() => setSearchParams({})}
            className="rounded-xl border border-indigo-200 bg-indigo-50 px-3.5 py-2 text-xs font-semibold text-indigo-700 hover:bg-indigo-100"
          >
            Filtered by Search #{jobIdParam} ×
          </button>
        )}
      </div>

      {/* Filters Bar */}
      <div className="surface-card grid gap-3 p-4 sm:grid-cols-5">
        <div className="relative sm:col-span-2">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
            placeholder="Search name, company, title, location..."
            className="form-control py-2 pl-9 pr-3"
          />
        </div>

        <select
          aria-label="Filter by status"
          value={statusFilter}
          onChange={(e) => {
            setStatusFilter(e.target.value as LeadStatus | '');
            setPage(1);
          }}
          className="form-control py-2"
        >
          <option value="">All Statuses</option>
          <option value="new">New</option>
          <option value="contacted">Contacted</option>
          <option value="replied">Replied</option>
          <option value="qualified">Qualified</option>
          <option value="rejected">Rejected</option>
        </select>

        <select
          aria-label="Filter by source"
          value={sourceFilter}
          onChange={(e) => {
            setSourceFilter(e.target.value);
            setPage(1);
          }}
          className="form-control py-2"
        >
          <option value="">All Sources</option>
          {sourceOptions.map((source) => (
            <option key={source} value={source}>
              {source}
            </option>
          ))}
        </select>

        <input
          type="number"
          min={0}
          max={100}
          value={minScore}
          onChange={(e) => {
            setMinScore(e.target.value === '' ? '' : Number(e.target.value));
            setPage(1);
          }}
          placeholder="Min score (0-100)"
          className="form-control py-2"
        />
      </div>

      {/* States */}
      {isLoading ? (
        <div className="surface-card flex h-48 items-center justify-center">
          <div className="h-7 w-7 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent" />
        </div>
      ) : isError ? (
        <div className="rounded-2xl border border-rose-200 bg-rose-50 p-7 text-center text-sm text-rose-700">
          Failed to load leads. Check your backend connection and try again.
        </div>
      ) : !data || data.items.length === 0 ? (
        <div className="surface-card border-dashed p-12 text-center">
          <Users className="mx-auto h-10 w-10 text-slate-300" />
          <h3 className="mt-3 text-sm font-semibold text-slate-900">
            {jobIdParam ? 'No new leads saved for this search' : 'No leads found'}
          </h3>
          <p className="mt-1 text-xs text-slate-500">
            {jobIdParam
              ? 'Leads already in your account are deduplicated across searches. View all saved leads or broaden your search.'
              : 'Run an AI search from the dashboard or import a CSV file to populate leads.'}
          </p>
          {jobIdParam && (
            <button
              onClick={() => setSearchParams({})}
              className="mt-4 rounded-xl border border-indigo-200 bg-indigo-50 px-4 py-2.5 text-sm font-semibold text-indigo-700 hover:bg-indigo-100"
            >
              View all saved leads
            </button>
          )}
          <button
            onClick={() => setImportModalOpen(true)}
            className={`${jobIdParam ? 'ml-2' : ''} primary-button mt-4 px-4 py-2.5 text-sm`}
          >
            Import CSV Leads
          </button>
        </div>
      ) : (
        <>
          <LeadsTable
            leads={data.items}
            selectedIds={selectedIds}
            onToggleSelect={handleToggleSelect}
            onToggleSelectAll={handleToggleSelectAll}
            onSelectLead={(lead: Lead) => setActiveLeadId(lead.id)}
            onStatusChange={handleStatusChange}
            onBulkStatusChange={handleBulkStatus}
            onDeleteSelected={handleDeleteSelected}
            deleting={deleteLeadsMutation.isPending}
            sort={sort}
            onSortChange={setSort}
            onExport={(fmt) => exportLeadsFile(fmt, queryParams)}
            onOpenImport={() => setImportModalOpen(true)}
          />

          {/* Pagination */}
          {data.total_pages > 1 && (
            <div className="flex items-center justify-between text-sm text-slate-600">
              <span>
                Page {data.page} of {data.total_pages}
              </span>
              <div className="flex gap-2">
                <button
                  disabled={page <= 1}
                  onClick={() => setPage((p) => p - 1)}
                  className="rounded-xl border border-slate-200 bg-white px-4 py-2 font-medium shadow-sm disabled:opacity-40"
                >
                  Previous
                </button>
                <button
                  disabled={page >= data.total_pages}
                  onClick={() => setPage((p) => p + 1)}
                  className="rounded-xl border border-slate-200 bg-white px-4 py-2 font-medium shadow-sm disabled:opacity-40"
                >
                  Next
                </button>
              </div>
            </div>
          )}
        </>
      )}

      <LeadDetailDrawer
        lead={leadDetail || null}
        loading={activeLeadId !== null && detailLoading}
        onClose={() => setActiveLeadId(null)}
        onAddNote={handleAddNote}
        onDeleteNote={handleDeleteNote}
        onDelete={handleDeleteLead}
        onStatusChange={handleStatusChange}
      />

      <CsvImportModal
        open={importModalOpen}
        onClose={() => setImportModalOpen(false)}
        onImported={refreshLeads}
      />
    </div>
  );
}
