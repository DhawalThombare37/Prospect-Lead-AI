import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { LeadsTable } from '../components/LeadsTable';
import type { Lead } from '../types';

const sampleLeads: Lead[] = [
  {
    id: 1,
    search_job_id: 10,
    full_name: 'Aarav Kulkarni',
    job_title: 'CTO',
    company: 'CloudPulse SaaS',
    company_size: '80-150',
    industry: 'SaaS',
    location: 'Pune, India',
    linkedin_url: 'https://example.com/profiles/aarav',
    email: 'aarav@cloudpulse.example.com',
    phone: null,
    company_summary: 'Builds FinOps SaaS.',
    score: 92,
    score_reason: 'Exact target title match; Industry aligned.',
    outreach_opener: 'Hi Aarav, loved CloudPulse!',
    source: 'mock',
    status: 'new',
    created_at: '2026-12-15T10:00:00Z',
  },
];

describe('LeadsTable', () => {
  it('renders leads, score badges, and fires export and status handlers', async () => {
    const user = userEvent.setup();
    const onExport = vi.fn();
    const onStatusChange = vi.fn();

    render(
      <LeadsTable
        leads={sampleLeads}
        selectedIds={[]}
        onToggleSelect={vi.fn()}
        onToggleSelectAll={vi.fn()}
        onSelectLead={vi.fn()}
        onStatusChange={onStatusChange}
        onBulkStatusChange={vi.fn()}
        onDeleteSelected={vi.fn()}
        deleting={false}
        sort="score_desc"
        onSortChange={vi.fn()}
        onExport={onExport}
        onOpenImport={vi.fn()}
      />
    );

    expect(screen.getByText('Aarav Kulkarni')).toBeInTheDocument();
    expect(screen.getByText('92/100')).toBeInTheDocument();

    await user.click(screen.getByText('Export CSV'));
    expect(onExport).toHaveBeenCalledWith('csv');

    const statusSelect = screen.getByLabelText('Status for Aarav Kulkarni');
    await user.selectOptions(statusSelect, 'qualified');
    expect(onStatusChange).toHaveBeenCalledWith(1, 'qualified');
  });
});
