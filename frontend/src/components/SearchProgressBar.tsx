import React from 'react';
import { CheckCircle2, Loader2, XCircle } from 'lucide-react';
import { Link } from 'react-router-dom';
import type { SearchJob } from '../types';

const STEP_LABELS: Record<string, string> = {
  queued: 'Queued for processing...',
  query_understanding: 'Step 1/6: Understanding your query...',
  searching_provider: 'Step 2/6: Searching lead provider...',
  deduplicating: 'Step 3/6: Deduplicating & checking suppression list...',
  scoring_leads: 'Step 4/6: AI scoring leads against query...',
  enriching_leads: 'Step 5/6: Enriching company summaries & openers...',
  completed: 'Step 6/6: Saved to database!',
  failed: 'Pipeline failed',
};

export function SearchProgressBar({ job }: { job: SearchJob }) {
  const isDone = job.status === 'completed';
  const isFailed = job.status === 'failed';

  return (
    <div className="surface-card p-5 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          {isDone ? (
            <CheckCircle2 className="h-5 w-5 text-emerald-600" />
          ) : isFailed ? (
            <XCircle className="h-5 w-5 text-rose-600" />
          ) : (
            <Loader2 className="h-5 w-5 animate-spin text-indigo-600" />
          )}
          <div>
            <p className="text-sm font-semibold text-slate-900">
              {STEP_LABELS[job.current_step] || job.current_step}
            </p>
            <p className="text-xs text-slate-500">
              Provider: <span className="font-medium">{job.provider}</span> •{' '}
              {job.progress_pct}% complete
            </p>
          </div>
        </div>

        {isDone && job.total_found > 0 && (
          <Link
            to={`/leads?jobId=${job.id}`}
            className="rounded-xl bg-indigo-600 px-4 py-2.5 text-xs font-semibold text-white shadow-sm hover:bg-indigo-700"
          >
            View {job.total_found} Leads
          </Link>
        )}
        {isDone && job.total_found === 0 && (
          <Link
            to="/leads"
            className="rounded-xl bg-indigo-600 px-4 py-2.5 text-xs font-semibold text-white shadow-sm hover:bg-indigo-700"
          >
            View Saved Leads
          </Link>
        )}
      </div>

      {isDone && job.total_found === 0 && (
        <p className="mt-3 text-xs text-slate-600">
          No new leads were saved. Profiles already in your account are skipped to prevent
          duplicates, so try viewing your saved leads or broadening the search.
        </p>
      )}

      <div className="mt-3 h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
        <div
          className={`h-full transition-all duration-300 ${
            isFailed ? 'bg-rose-500' : isDone ? 'bg-emerald-500' : 'bg-indigo-600'
          }`}
          style={{ width: `${Math.max(5, job.progress_pct)}%` }}
        />
      </div>

      {isFailed && job.error_message && (
        <p className="mt-2 rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">
          {job.error_message}
        </p>
      )}
    </div>
  );
}
