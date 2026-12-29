import React, { useState } from 'react';
import { Upload, X } from 'lucide-react';
import { importCsvFile } from '../api/leads';

interface Props {
  open: boolean;
  onClose: () => void;
  onImported: () => void;
}

export function CsvImportModal({ open, onClose, onImported }: Props) {
  const [file, setFile] = useState<File | null>(null);
  const [targetQuery, setTargetQuery] = useState(
    'CTOs and engineering leaders at SaaS startups'
  );
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!open) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      setError('Please choose a .csv file to upload.');
      return;
    }
    setLoading(true);
    setError(null);
    try {
      await importCsvFile(file, targetQuery);
      onImported();
      onClose();
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'CSV import failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4">
      <div className="w-full max-w-md rounded-3xl border border-slate-200 bg-white p-6 shadow-2xl">
        <div className="flex items-center justify-between">
          <h3 className="text-base font-bold text-slate-900">Import CSV Leads</h3>
          <button
            onClick={onClose}
            className="rounded p-1 text-slate-500 hover:bg-slate-100"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <p className="mt-1 text-xs text-slate-500">
          Upload exported Sales Navigator, LinkedIn, or CRM CSV files. Imported leads
          are automatically deduplicated, checked against your suppression list, and AI-scored.
        </p>

        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <label className="block">
            <span className="text-xs font-medium text-slate-700">
              Scoring Reference Query
            </span>
            <input
              type="text"
              value={targetQuery}
              onChange={(e) => setTargetQuery(e.target.value)}
              className="form-control mt-2 py-2"
            />
          </label>

          <label className="block">
            <span className="text-xs font-medium text-slate-700">CSV File</span>
            <input
              type="file"
              accept=".csv"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="mt-2 block w-full rounded-xl border border-dashed border-slate-300 bg-slate-50 p-3 text-xs text-slate-600 file:mr-3 file:rounded-lg file:border-0 file:bg-indigo-50 file:px-3 file:py-2 file:text-xs file:font-semibold file:text-indigo-700 hover:file:bg-indigo-100"
            />
          </label>

          {error && (
            <p className="rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {error}
            </p>
          )}

          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-slate-300 px-3.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading}
              className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              <Upload className="h-3.5 w-3.5" />
              {loading ? 'Importing...' : 'Upload & Score'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
