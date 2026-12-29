import React, { useState } from 'react';
import {
  Building2,
  Check,
  Copy,
  ExternalLink,
  Mail,
  MapPin,
  MessageSquarePlus,
  Sparkles,
  Trash2,
  X,
} from 'lucide-react';
import type { LeadDetail, LeadStatus } from '../types';
import { ScoreBadge } from './StatusBadge';

interface Props {
  lead: LeadDetail | null;
  loading: boolean;
  onClose: () => void;
  onAddNote: (leadId: number, note: string) => Promise<void>;
  onDeleteNote: (leadId: number, noteId: number) => Promise<void>;
  onDelete: (leadId: number) => Promise<void>;
  onStatusChange: (leadId: number, status: LeadStatus) => Promise<void>;
}

export function LeadDetailDrawer({
  lead,
  loading,
  onClose,
  onAddNote,
  onDeleteNote,
  onDelete,
  onStatusChange,
}: Props) {
  const [noteText, setNoteText] = useState('');
  const [copied, setCopied] = useState(false);
  const [submittingNote, setSubmittingNote] = useState(false);
  const [deletingNoteId, setDeletingNoteId] = useState<number | null>(null);
  const [noteError, setNoteError] = useState<string | null>(null);

  if (!lead && !loading) return null;

  const handleCopyOpener = async () => {
    if (!lead?.outreach_opener) return;
    await navigator.clipboard.writeText(lead.outreach_opener);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  const handleNoteSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!lead || !noteText.trim()) return;
    setSubmittingNote(true);
    setNoteError(null);
    try {
      await onAddNote(lead.id, noteText.trim());
      setNoteText('');
    } catch {
      setNoteError('Could not add the note. Please try again.');
    } finally {
      setSubmittingNote(false);
    }
  };

  const handleNoteDelete = async (noteId: number) => {
    if (!lead || !window.confirm('Delete this note? This cannot be undone.')) return;
    setDeletingNoteId(noteId);
    setNoteError(null);
    try {
      await onDeleteNote(lead.id, noteId);
    } catch {
      setNoteError('Could not delete the note. Please try again.');
    } finally {
      setDeletingNoteId(null);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-slate-900/40 backdrop-blur-xs">
      <div className="flex h-full w-full max-w-lg flex-col bg-white shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-100 px-6 py-5">
          <h2 className="text-base font-semibold text-slate-950">Lead details</h2>
          <button
            onClick={onClose}
            aria-label="Close drawer"
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {loading || !lead ? (
          <div className="flex flex-1 items-center justify-center">
            <div className="h-7 w-7 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent" />
          </div>
        ) : (
          <div className="flex-1 space-y-6 overflow-y-auto p-6">
            {/* Header Info */}
            <div className="flex items-start justify-between gap-4">
              <div>
                <h3 className="text-xl font-bold text-slate-900">{lead.full_name}</h3>
                <p className="text-sm text-slate-600">{lead.job_title || 'No title'}</p>
                <div className="mt-2 flex flex-wrap gap-3 text-xs text-slate-500">
                  {lead.company && (
                    <span className="inline-flex items-center gap-1">
                      <Building2 className="h-3.5 w-3.5" />
                      {lead.company}
                      {lead.company_size ? ` (${lead.company_size})` : ''}
                    </span>
                  )}
                  {lead.location && (
                    <span className="inline-flex items-center gap-1">
                      <MapPin className="h-3.5 w-3.5" />
                      {lead.location}
                    </span>
                  )}
                </div>
              </div>
              <ScoreBadge score={lead.score} />
            </div>

            {/* Contact & Links */}
            <div className="grid gap-2 rounded-2xl border border-slate-200 bg-slate-50/80 p-4 text-xs">
              <div className="flex items-center justify-between">
                <span className="text-slate-500">Email</span>
                <span className="inline-flex items-center gap-1 font-medium text-slate-800">
                  <Mail className="h-3.5 w-3.5 text-slate-400" />
                  {lead.email || 'Not disclosed'}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-500">Profile URL</span>
                {lead.linkedin_url ? (
                  <a
                    href={lead.linkedin_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 font-medium text-indigo-600 hover:underline"
                  >
                    Open profile
                    <ExternalLink className="h-3 w-3" />
                  </a>
                ) : (
                  <span className="text-slate-400">N/A</span>
                )}
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-500">Source</span>
                <span className="font-medium text-slate-800">{lead.source}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-500">Status</span>
                <select
                  value={lead.status}
                  onChange={(e) => onStatusChange(lead.id, e.target.value as LeadStatus)}
                  className="rounded border border-slate-300 bg-white px-2 py-0.5 text-xs font-medium capitalize"
                >
                  {(['new', 'contacted', 'replied', 'qualified', 'rejected'] as LeadStatus[]).map(
                    (s) => (
                      <option key={s} value={s}>
                        {s}
                      </option>
                    )
                  )}
                </select>
              </div>
            </div>

            {/* Lead-fit and conversation guidance */}
            <div className="space-y-4 rounded-2xl border border-indigo-100 bg-indigo-50/50 p-5">
              <div className="flex items-center gap-2">
                <Sparkles className="h-4 w-4 text-indigo-600" />
                <h4 className="text-xs font-semibold uppercase tracking-wide text-indigo-800">
                  Lead Research
                </h4>
              </div>
              <p className="text-xs text-slate-500">
                AI suggestions use the available lead profile and your offer context. Review before sending.
              </p>
              <div>
                <h5 className="text-xs font-semibold text-slate-600">Lead Fit Breakdown</h5>
                <p className="mt-1 text-sm text-slate-700">
                  {lead.fit_analysis || lead.score_reason || 'No fit breakdown is available.'}
                </p>
              </div>
              <div>
                <h5 className="text-xs font-semibold text-slate-600">Conversation Angle</h5>
                <p className="mt-1 text-sm text-slate-700">
                  {lead.conversation_angle ||
                    `Ask about current priorities in their ${lead.job_title || 'role'} at ${lead.company || 'their company'} before pitching.`}
                </p>
              </div>
            </div>

            {/* Company Summary */}
            {lead.company_summary && (
              <div>
                <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                  Company Summary
                </h4>
                <p className="mt-1.5 text-sm text-slate-700">{lead.company_summary}</p>
              </div>
            )}

            {/* Personalized Outreach Opener */}
            <div>
              <div className="flex items-center justify-between">
                <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                  Personalized Outreach Draft
                </h4>
                {lead.outreach_opener && (
                  <button
                    onClick={handleCopyOpener}
                    className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:text-indigo-800"
                  >
                    {copied ? (
                      <>
                        <Check className="h-3.5 w-3.5" />
                        Copied
                      </>
                    ) : (
                      <>
                        <Copy className="h-3.5 w-3.5" />
                        Copy
                      </>
                    )}
                  </button>
                )}
              </div>
              <p className="mt-1.5 whitespace-pre-line rounded-2xl border border-indigo-100 bg-indigo-50/70 p-4 text-sm leading-7 text-slate-800">
                {lead.outreach_opener || 'No outreach opener generated.'}
              </p>
            </div>

            {/* Notes */}
            <div>
              <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Notes ({lead.notes.length})
              </h4>
              {noteError && (
                <p role="alert" className="mt-2 text-xs text-rose-700">
                  {noteError}
                </p>
              )}
              <form onSubmit={handleNoteSubmit} className="mt-2 flex gap-2">
                <input
                  type="text"
                  value={noteText}
                  onChange={(e) => setNoteText(e.target.value)}
                  placeholder="Add follow-up note..."
                  className="flex-1 rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none"
                />
                <button
                  type="submit"
                  disabled={submittingNote || !noteText.trim()}
                  className="inline-flex items-center gap-1 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
                >
                  <MessageSquarePlus className="h-3.5 w-3.5" />
                  Add
                </button>
              </form>

              <div className="mt-3 space-y-2">
                {lead.notes.map((n) => (
                  <div
                    key={n.id}
                    className="flex items-start justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50 p-2.5 text-xs text-slate-700"
                  >
                    <div className="min-w-0">
                      <p>{n.note}</p>
                      <span className="mt-1 block text-[11px] text-slate-400">
                        {new Date(n.created_at).toLocaleString()}
                      </span>
                    </div>
                    <button
                      type="button"
                      aria-label={`Delete note: ${n.note}`}
                      title="Delete note"
                      disabled={deletingNoteId === n.id}
                      onClick={() => void handleNoteDelete(n.id)}
                      className="shrink-0 rounded-md p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600 disabled:opacity-50"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {lead && (
          <div className="border-t border-slate-200 px-6 py-3">
            <button
              onClick={() => onDelete(lead.id)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-100"
            >
              <Trash2 className="h-3.5 w-3.5" />
              Permanently delete lead
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
