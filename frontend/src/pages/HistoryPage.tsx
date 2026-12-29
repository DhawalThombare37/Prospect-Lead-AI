import React from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { Clock, ExternalLink, Trash2 } from 'lucide-react';
import { deleteSearchJob, fetchSearchHistory } from '../api/searches';

export function HistoryPage() {
  const queryClient = useQueryClient();
  const { data: jobs = [], isLoading, isError } = useQuery({
    queryKey: ['searchHistory'],
    queryFn: fetchSearchHistory,
  });

  const deleteSearch = useMutation({
    mutationFn: deleteSearchJob,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['searchHistory'] });
      await queryClient.invalidateQueries({ queryKey: ['leads'] });
    },
  });

  const handleDelete = async (jobId: number) => {
    if (
      !window.confirm(
        'Delete this search from history? Saved leads will remain in your Leads list.'
      )
    ) {
      return;
    }
    deleteSearch.mutate(jobId);
  };

  return (
    <div className="space-y-7">
      <div>
        <p className="text-xs font-semibold uppercase tracking-[0.16em] text-indigo-600">
          Activity
        </p>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight text-slate-950">Search history</h1>
        <p className="mt-2 text-sm leading-6 text-slate-600">
          Review previous AI search runs, extracted filters, and generated lead counts.
        </p>
      </div>

      {deleteSearch.isError && (
        <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          Could not delete this search. Please try again.
        </p>
      )}

      {isLoading ? (
        <div className="surface-card flex h-40 items-center justify-center">
          <div className="h-7 w-7 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent" />
        </div>
      ) : isError ? (
        <div className="rounded-2xl border border-rose-200 bg-rose-50 p-7 text-center text-sm text-rose-700">
          Failed to load search history.
        </div>
      ) : jobs.length === 0 ? (
        <div className="surface-card border-dashed p-12 text-center">
          <Clock className="mx-auto h-10 w-10 text-slate-300" />
          <h3 className="mt-3 text-sm font-semibold text-slate-900">No searches yet</h3>
          <p className="mt-1 text-xs text-slate-500">
            Run your first AI search on the dashboard to see job logs here.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {jobs.map((job) => (
            <div
              key={job.id}
              className="surface-card flex flex-wrap items-center justify-between gap-4 p-5 sm:p-6"
            >
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span className="text-sm font-semibold leading-6 text-slate-900">
                    {job.raw_query}
                  </span>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-xs font-medium capitalize ${
                      job.status === 'completed'
                        ? 'bg-emerald-50 text-emerald-700'
                        : job.status === 'failed'
                        ? 'bg-rose-50 text-rose-700'
                        : 'bg-amber-50 text-amber-700'
                    }`}
                  >
                    {job.status}
                  </span>
                </div>
                <p className="text-xs text-slate-500">
                  Provider: <span className="font-medium">{job.provider}</span> • Results:{' '}
                  <span className="font-medium">{job.total_found}</span> •{' '}
                  {new Date(job.created_at).toLocaleString()}
                </p>
              </div>

              <div className="flex items-center gap-2">
                <Link
                  to={`/leads?jobId=${job.id}`}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-sm hover:bg-slate-50"
                >
                  View Leads
                  <ExternalLink className="h-3.5 w-3.5" />
                </Link>
                <button
                  type="button"
                  onClick={() => handleDelete(job.id)}
                  disabled={job.status === 'pending' || job.status === 'running'}
                  aria-label={`Delete search ${job.id}`}
                  className="rounded-xl border border-rose-200 p-2.5 text-rose-600 hover:bg-rose-50 disabled:cursor-not-allowed disabled:opacity-40"
                  title={
                    job.status === 'pending' || job.status === 'running'
                      ? 'Wait for the search to finish before deleting it'
                      : 'Delete search history'
                  }
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
