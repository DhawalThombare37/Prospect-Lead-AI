import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Play, Sparkles, Wand2 } from 'lucide-react';
import {
  createSearchJob,
  fetchSearchJob,
  parseQueryPreview,
} from '../api/searches';
import { fetchProviders } from '../api/settings';
import { FilterPreviewEditor } from '../components/FilterPreviewEditor';
import { SearchProgressBar } from '../components/SearchProgressBar';
import type { SearchFilters } from '../types';

const EXAMPLE_QUERIES = [
  'Find CTOs at SaaS startups in Pune with 50-200 employees',
  'VP of Engineering at FinTech companies in Bengaluru',
  'Founders at AI DevTools startups in San Francisco',
];

export function DashboardPage() {
  const [query, setQuery] = useState(EXAMPLE_QUERIES[0]);
  const [provider, setProvider] = useState('github');
  const [limit, setLimit] = useState('25');
  const [enrich, setEnrich] = useState(true);
  const [offerContext, setOfferContext] = useState('');
  const limitValue = Number(limit);
  const isValidLimit = Number.isInteger(limitValue) && limitValue >= 1 && limitValue <= 200;

  const [parsedFilters, setParsedFilters] = useState<SearchFilters | null>(null);
  const [clarifyingQuestions, setClarifyingQuestions] = useState<string[]>([]);
  const [parsing, setParsing] = useState(false);
  const [launching, setLaunching] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeJobId, setActiveJobId] = useState<number | null>(null);

  const { data: providers = [] } = useQuery({
    queryKey: ['providers'],
    queryFn: fetchProviders,
  });

  const { data: activeJob } = useQuery({
    queryKey: ['searchJob', activeJobId],
    queryFn: () => fetchSearchJob(activeJobId!),
    enabled: activeJobId !== null,
    refetchInterval: (q) => {
      const status = q.state.data?.status;
      if (status === 'completed' || status === 'failed') return false;
      return 1000;
    },
  });

  const handlePreviewFilters = async () => {
    if (!query.trim() || !isValidLimit) return;
    setParsing(true);
    setError(null);
    try {
      const res = await parseQueryPreview(query.trim(), limitValue);
      setParsedFilters(res.filters);
      setClarifyingQuestions(res.clarifying_questions);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to parse query.');
    } finally {
      setParsing(false);
    }
  };

  const handleRunSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim() || !isValidLimit) return;
    setLaunching(true);
    setError(null);
    try {
      const res = await createSearchJob({
        query: query.trim(),
        offer_context: offerContext.trim() || undefined,
        provider,
        limit: limitValue,
        parsed_filters: parsedFilters,
        enrich,
      });
      setActiveJobId(res.job_id);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Could not start search job.');
    } finally {
      setLaunching(false);
    }
  };

  return (
    <div className="space-y-7">
      <div>
        <p className="text-xs font-semibold uppercase tracking-[0.16em] text-indigo-600">
          Prospecting
        </p>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight text-slate-950">
          Find your next best-fit leads
        </h1>
        <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-600">
          Describe who you want to reach. Review the search criteria, choose a data source,
          and let AI help prioritize the results.
        </p>
      </div>

      <form
        onSubmit={handleRunSearch}
        className="surface-card space-y-6 p-5 sm:p-7"
      >
        <label className="block">
          <span className="text-sm font-semibold text-slate-800">
            Who are you looking to reach?
          </span>
          <textarea
            rows={3}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="e.g., Find CTOs at SaaS startups in Pune with 50-200 employees"
            className="form-control mt-2 resize-y"
          />
        </label>

        <div>
          <label
            htmlFor="offer-context"
            className="block text-sm font-semibold text-slate-800"
          >
            What are you offering? <span className="font-normal text-slate-400">Optional</span>
          </label>
          <textarea
            id="offer-context"
            aria-label="What are you offering? (optional)"
            rows={2}
            maxLength={500}
            value={offerContext}
            onChange={(e) => setOfferContext(e.target.value)}
            placeholder="e.g., An AI assistant that helps engineering teams spot workflow bottlenecks"
            className="form-control mt-2 resize-y"
          />
          <span className="mt-2 block text-xs leading-5 text-slate-500">
            Used only for drafts from this search. Leave blank for a neutral conversation starter.
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className="mr-1 text-xs font-medium text-slate-500">Try a prompt</span>
          {EXAMPLE_QUERIES.map((ex) => (
            <button
              key={ex}
              type="button"
              onClick={() => {
                setQuery(ex);
                setParsedFilters(null);
              }}
              className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs text-slate-600 hover:border-indigo-300 hover:bg-indigo-50 hover:text-indigo-700"
            >
              {ex}
            </button>
          ))}
        </div>

        <div className="grid gap-4 border-t border-slate-100 pt-5 sm:grid-cols-3">
          <label className="block">
            <span className="text-sm font-medium text-slate-700">Data source</span>
            <select
              aria-label="Lead Provider"
              value={provider}
              onChange={(e) => setProvider(e.target.value)}
              className="form-control mt-2"
            >
              {providers.length === 0 ? (
                <option value="mock">Mock Provider (Free Demo Data)</option>
              ) : (
                providers
                  .filter((p) => p.name !== 'csv')
                  .map((p) => (
                    <option
                      key={p.name}
                      value={p.name}
                      disabled={!p.configured}
                    >
                      {p.display_name}
                      {!p.configured ? ' — Configure key in Settings' : ''}
                    </option>
                  ))
              )}
            </select>
          </label>

          <label className="block">
            <span className="text-sm font-medium text-slate-700">Maximum leads</span>
            <input
              type="number"
              required
              min={1}
              max={200}
              value={limit}
              onChange={(e) => setLimit(e.target.value)}
              aria-label="Max Leads"
              aria-invalid={!isValidLimit}
              className="form-control mt-2"
            />
            {!isValidLimit && (
              <span className="mt-2 block text-xs text-rose-700">
                Enter a number from 1 to 200.
              </span>
            )}
          </label>

          <div className="flex items-end">
            <label className="flex min-h-11 cursor-pointer items-center gap-3 rounded-xl border border-slate-200 px-3 text-sm text-slate-700">
              <input
                type="checkbox"
                checked={enrich}
                onChange={(e) => setEnrich(e.target.checked)}
                className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
              />
              Generate AI insights and outreach drafts
            </label>
          </div>
        </div>

        {error && (
          <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
            {error}
          </div>
        )}

        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={handlePreviewFilters}
            disabled={parsing || !query.trim() || !isValidLimit}
            className="inline-flex min-h-11 items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 shadow-sm hover:bg-slate-50 disabled:opacity-50"
          >
            <Wand2 className="h-4 w-4 text-indigo-600" />
            {parsing ? 'Parsing...' : 'Preview & Edit Filters'}
          </button>

          <button
            type="submit"
            disabled={launching || !query.trim()}
            className="primary-button gap-2 px-5"
          >
            {launching ? (
              <Sparkles className="h-4 w-4 animate-pulse" />
            ) : (
              <Play className="h-4 w-4" />
            )}
            {launching ? 'Starting Agent...' : 'Run AI Lead Search'}
          </button>
        </div>
      </form>

      {/* Editable Filter Preview */}
      {parsedFilters && (
        <FilterPreviewEditor
          filters={parsedFilters}
          clarifyingQuestions={clarifyingQuestions}
          onChange={setParsedFilters}
        />
      )}

      {/* Live Job Progress */}
      {activeJob && <SearchProgressBar job={activeJob} />}
    </div>
  );
}
