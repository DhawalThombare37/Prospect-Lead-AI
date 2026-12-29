import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { LeadDetailDrawer } from '../components/LeadDetailDrawer';
import type { LeadDetail } from '../types';

const detailLead: LeadDetail = {
  id: 1,
  search_job_id: 10,
  full_name: 'Meera Deshmukh',
  job_title: 'Chief Technology Officer',
  company: 'StackFlow India',
  company_size: '50-120',
  industry: 'SaaS',
  location: 'Pune, India',
  linkedin_url: 'https://example.com/profiles/meera',
  email: 'meera@stackflow.example.com',
  phone: null,
  company_summary: 'Automates developer analytics.',
  score: 88,
  score_reason: 'Strong C-level match in Pune SaaS.',
  outreach_opener: 'Hi Meera, noticed your work at StackFlow India!',
  source: 'mock',
  fit_analysis: 'CTO role and SaaS company match the target.',
  conversation_angle: 'Ask how the team is approaching SaaS priorities.',
  status: 'new',
  created_at: '2026-12-15T10:00:00Z',
  notes: [
    {
      id: 1,
      lead_id: 1,
      note: 'Warm intro available.',
      created_at: '2026-12-15T11:00:00Z',
    },
  ],
};

describe('LeadDetailDrawer', () => {
  it('displays score reason, outreach opener, notes, and submits new notes', async () => {
    const user = userEvent.setup();
    const onAddNote = vi.fn().mockResolvedValue(undefined);

    render(
      <LeadDetailDrawer
        lead={detailLead}
        loading={false}
        onClose={vi.fn()}
        onAddNote={onAddNote}
        onDeleteNote={vi.fn().mockResolvedValue(undefined)}
        onDelete={vi.fn()}
        onStatusChange={vi.fn()}
      />
    );

    expect(screen.getByText('Meera Deshmukh')).toBeInTheDocument();
    expect(screen.getByText('CTO role and SaaS company match the target.')).toBeInTheDocument();
    expect(screen.getByText('Lead Fit Breakdown')).toBeInTheDocument();
    expect(screen.getByText('Conversation Angle')).toBeInTheDocument();
    expect(screen.getByText('Warm intro available.')).toBeInTheDocument();

    const noteInput = screen.getByPlaceholderText('Add follow-up note...');
    await user.type(noteInput, 'Scheduled call');
    await user.click(screen.getByText('Add'));

    expect(onAddNote).toHaveBeenCalledWith(1, 'Scheduled call');
  });

  it('confirms before deleting an individual note', async () => {
    const user = userEvent.setup();
    const onDeleteNote = vi.fn().mockResolvedValue(undefined);
    vi.spyOn(window, 'confirm').mockReturnValue(true);

    render(
      <LeadDetailDrawer
        lead={detailLead}
        loading={false}
        onClose={vi.fn()}
        onAddNote={vi.fn().mockResolvedValue(undefined)}
        onDeleteNote={onDeleteNote}
        onDelete={vi.fn()}
        onStatusChange={vi.fn()}
      />
    );

    await user.click(screen.getByRole('button', { name: 'Delete note: Warm intro available.' }));

    expect(window.confirm).toHaveBeenCalledWith('Delete this note? This cannot be undone.');
    expect(onDeleteNote).toHaveBeenCalledWith(1, 1);
  });
});
