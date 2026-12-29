import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { KeyRound, ShieldBan, Trash2 } from 'lucide-react';
import {
  addSuppressionEntry,
  deleteProviderKey,
  deleteSuppressionEntry,
  fetchProviderKeys,
  fetchProviders,
  fetchSuppressionList,
  saveProviderKey,
} from '../api/settings';

export function SettingsPage() {
  const queryClient = useQueryClient();
  const [providerName, setProviderName] = useState('hunter');
  const [apiKey, setApiKey] = useState('');
  const [keyMsg, setKeyMsg] = useState<string | null>(null);

  const [suppEmail, setSuppEmail] = useState('');
  const [suppUrl, setSuppUrl] = useState('');
  const [suppErr, setSuppErr] = useState<string | null>(null);

  const { data: providers = [] } = useQuery({
    queryKey: ['providers'],
    queryFn: fetchProviders,
  });

  const { data: savedKeys = [] } = useQuery({
    queryKey: ['providerKeys'],
    queryFn: fetchProviderKeys,
  });

  const { data: suppressions = [] } = useQuery({
    queryKey: ['suppressionList'],
    queryFn: fetchSuppressionList,
  });

  const handleSaveKey = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!apiKey.trim()) return;
    await saveProviderKey(providerName, apiKey.trim());
    setApiKey('');
    setKeyMsg(`Encrypted key saved for ${providerName}.`);
    queryClient.invalidateQueries({ queryKey: ['providerKeys'] });
    queryClient.invalidateQueries({ queryKey: ['providers'] });
  };

  const handleDeleteKey = async (name: string) => {
    await deleteProviderKey(name);
    queryClient.invalidateQueries({ queryKey: ['providerKeys'] });
    queryClient.invalidateQueries({ queryKey: ['providers'] });
  };

  const handleAddSuppression = async (e: React.FormEvent) => {
    e.preventDefault();
    setSuppErr(null);
    if (!suppEmail.trim() && !suppUrl.trim()) {
      setSuppErr('Provide an email or profile URL.');
      return;
    }
    try {
      await addSuppressionEntry({
        email: suppEmail.trim() || undefined,
        linkedin_url: suppUrl.trim() || undefined,
      });
      setSuppEmail('');
      setSuppUrl('');
      queryClient.invalidateQueries({ queryKey: ['suppressionList'] });
    } catch (err: any) {
      setSuppErr(err?.response?.data?.detail || 'Could not add suppression entry.');
    }
  };

  const handleDeleteSuppression = async (id: number) => {
    await deleteSuppressionEntry(id);
    queryClient.invalidateQueries({ queryKey: ['suppressionList'] });
  };

  return (
    <div className="space-y-7">
      <div>
        <p className="text-xs font-semibold uppercase tracking-[0.16em] text-indigo-600">
          Workspace
        </p>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight text-slate-950">Settings</h1>
        <p className="mt-2 max-w-3xl text-sm leading-6 text-slate-600">
          Free providers work immediately with no keys. Optional API keys are encrypted
          server-side using Fernet and are isolated to the signed-in account. Configure a
          stable FERNET_KEY on the server before production use. Manage your GDPR/DPDP
          suppression list below.
        </p>
      </div>

      {/* Free & Paid Provider Overview */}
      <div className="surface-card p-5 sm:p-6">
        <h2 className="text-base font-semibold text-slate-950">Available lead providers</h2>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {providers.map((p) => (
            <div
              key={p.name}
              className="rounded-2xl border border-slate-200 bg-slate-50/80 p-4"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-sm font-semibold text-slate-900">
                  {p.display_name}
                </span>
                <span
                  className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                    p.is_free
                      ? 'bg-emerald-50 text-emerald-700'
                      : 'bg-slate-200 text-slate-700'
                  }`}
                >
                  {p.is_free ? 'Free' : 'API Key'}
                </span>
              </div>
              <p className="mt-1 text-xs text-slate-600">{p.description}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Encrypted Provider API Keys */}
      <div className="surface-card p-5 sm:p-6">
        <div className="flex items-center gap-2">
          <KeyRound className="h-4 w-4 text-indigo-600" />
          <h2 className="text-base font-semibold text-slate-950">
            Optional Provider API Keys (Fernet Encrypted)
          </h2>
        </div>

        <form onSubmit={handleSaveKey} className="mt-5 flex flex-wrap gap-3">
          <select
            value={providerName}
            onChange={(e) => setProviderName(e.target.value)}
            className="form-control min-w-[240px] flex-1 py-2"
          >
            <option value="github">GitHub (optional token for higher rate limits)</option>
            <option value="hunter">Hunter.io (free monthly credits may apply)</option>
            <option value="apollo">Apollo.io</option>
            <option value="prospeo">Prospeo (credits apply per search page)</option>
            <option value="pdl">People Data Labs</option>
          </select>

          <input
            type="password"
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
            placeholder="Paste API key..."
            className="form-control min-w-[240px] flex-1 py-2"
          />

          <button
            type="submit"
            className="primary-button py-2"
          >
            Save Encrypted Key
          </button>
        </form>

        <p className="mt-2 text-xs text-slate-500">
          Add your own Apollo API key here; shared server keys are not used. API access
          depends on your plan, and search results do not include email or phone.
          Prospeo search costs 1 credit
          per non-empty page (up to 25 leads) and does not reveal email or mobile; those
          require separate enrichment.
        </p>

        {keyMsg && (
          <p className="mt-2 text-xs font-medium text-emerald-700">{keyMsg}</p>
        )}

        <div className="mt-4 space-y-2">
          {savedKeys.map((k) => (
            <div
              key={k.provider_name}
              className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50/80 px-4 py-3 text-xs"
            >
              <div>
                <span className="font-semibold uppercase text-slate-800">
                  {k.provider_name}
                </span>{' '}
                <span className="ml-2 font-mono text-slate-500">{k.masked_key}</span>
              </div>
              <button
                onClick={() => handleDeleteKey(k.provider_name)}
                className="text-rose-600 hover:text-rose-800"
                title="Remove key"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          ))}
        </div>
      </div>

      {/* Suppression List */}
      <div className="surface-card p-5 sm:p-6">
        <div className="flex items-center gap-2">
          <ShieldBan className="h-4 w-4 text-rose-600" />
          <h2 className="text-base font-semibold text-slate-950">
            GDPR / DPDP Opt-Out & Suppression List
          </h2>
        </div>
        <p className="mt-1 text-xs text-slate-500">
          Add an email, profile URL, or both. Matching contacts are skipped in future
          searches and CSV imports for your account. This does not erase an existing lead;
          delete that lead separately if erasure is requested.
        </p>

        <form onSubmit={handleAddSuppression}         className="mt-5 grid gap-3 sm:grid-cols-3">
          <input
            type="email"
            value={suppEmail}
            onChange={(e) => setSuppEmail(e.target.value)}
            placeholder="optout@company.com"
            className="form-control py-2"
          />
          <input
            type="url"
            value={suppUrl}
            onChange={(e) => setSuppUrl(e.target.value)}
            placeholder="https://example.com/profiles/..."
            className="form-control py-2"
          />
          <button
            type="submit"
            className="rounded-xl bg-slate-900 px-4 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-slate-800"
          >
            Add to Suppression List
          </button>
        </form>

        {suppErr && (
          <p className="mt-2 text-xs text-rose-700">{suppErr}</p>
        )}

        <div className="mt-4 space-y-2">
          {suppressions.length === 0 ? (
            <p className="text-xs text-slate-400">No suppressed contacts yet.</p>
          ) : (
            suppressions.map((entry) => (
              <div
                key={entry.id}
                className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50/80 px-4 py-3 text-xs"
              >
                <div className="space-x-3">
                  {entry.email && (
                    <span className="font-medium text-slate-800">{entry.email}</span>
                  )}
                  {entry.linkedin_url && (
                    <span className="text-slate-500">{entry.linkedin_url}</span>
                  )}
                </div>
                <button
                  onClick={() => handleDeleteSuppression(entry.id)}
                  className="text-rose-600 hover:text-rose-800"
                  title="Remove from suppression list"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
