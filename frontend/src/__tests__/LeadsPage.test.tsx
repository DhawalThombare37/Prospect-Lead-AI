import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import * as leadsApi from '../api/leads';
import { LeadsPage } from '../pages/LeadsPage';
import type { Lead, LeadDetail } from '../types';

vi.mock('../api/leads', () => ({
  addLeadNote: vi.fn(),
  bulkUpdateLeadStatus: vi.fn(),
  deleteAllLeads: vi.fn().mockResolvedValue({ deleted: 1 }),
  deleteLead: vi.fn(),
  deleteSelectedLeads: vi.fn().mockResolvedValue({ deleted: 1 }),
  exportLeadsFile: vi.fn(),
  fetchLeadDetail: vi.fn(),
  fetchLeadSources: vi.fn().mockResolvedValue(['github', 'prospeo']),
  fetchLeads: vi.fn().mockResolvedValue({
    items: [],
    total: 0,
    page: 1,
    page_size: 20,
    total_pages: 0,
  }),
  updateLeadStatus: vi.fn(),
}));

const savedLead: Lead = {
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
};

const savedLeadDetail: LeadDetail = {
  ...savedLead,
  notes: [],
  fit_analysis: null,
  conversation_angle: null,
};

describe('LeadsPage', () => {
  it('filters leads by source', async () => {
    const user = userEvent.setup();
    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });

    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <LeadsPage />
        </MemoryRouter>
      </QueryClientProvider>
    );

    await user.selectOptions(
      await screen.findByRole('combobox', { name: 'Filter by source' }),
      await screen.findByRole('option', { name: 'prospeo' })
    );

    await waitFor(() =>
      expect(leadsApi.fetchLeads).toHaveBeenLastCalledWith(
        expect.objectContaining({ source: 'prospeo' })
      )
    );
  });

  it('lets users view saved leads when a search has no new leads', async () => {
    const user = userEvent.setup();
    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });

    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter initialEntries={['/leads?jobId=7']}>
          <LeadsPage />
        </MemoryRouter>
      </QueryClientProvider>
    );

    expect(await screen.findByText('No new leads saved for this search')).toBeInTheDocument();
    expect(
      screen.getByText(/Leads already in your account are deduplicated across searches/)
    ).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'View all saved leads' }));

    await waitFor(() =>
      expect(leadsApi.fetchLeads).toHaveBeenLastCalledWith(
        expect.objectContaining({ search_job_id: undefined })
      )
    );
  });

  it('confirms bulk and all-lead deletion without adding suppressions', async () => {
    const user = userEvent.setup();
    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
    vi.mocked(leadsApi.fetchLeads).mockResolvedValue({
      items: [savedLead],
      total: 1,
      page: 1,
      page_size: 20,
      total_pages: 1,
    });
    const confirmSpy = vi.spyOn(window, 'confirm').mockReturnValue(true);

    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <LeadsPage />
        </MemoryRouter>
      </QueryClientProvider>
    );

    await user.click(await screen.findByRole('checkbox', { name: 'Select Aarav Kulkarni' }));
    await user.click(screen.getByRole('button', { name: 'Delete selected' }));
    await waitFor(() =>
      expect(leadsApi.deleteSelectedLeads).toHaveBeenCalledWith([savedLead.id])
    );
    expect(confirmSpy).toHaveBeenCalledWith(
      expect.stringContaining('not be added to the suppression list')
    );

    await user.click(screen.getByRole('button', { name: 'Delete all saved leads' }));
    await waitFor(() => expect(leadsApi.deleteAllLeads).toHaveBeenCalled());
    expect(confirmSpy).toHaveBeenLastCalledWith(
      expect.stringContaining('ALL saved leads in your account')
    );
    confirmSpy.mockRestore();
  });

  it('confirms individual lead deletion and explains it can reappear', async () => {
    const user = userEvent.setup();
    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
    vi.mocked(leadsApi.fetchLeads).mockResolvedValue({
      items: [savedLead],
      total: 1,
      page: 1,
      page_size: 20,
      total_pages: 1,
    });
    vi.mocked(leadsApi.fetchLeadDetail).mockResolvedValue(savedLeadDetail);
    const confirmSpy = vi.spyOn(window, 'confirm').mockReturnValue(true);

    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <LeadsPage />
        </MemoryRouter>
      </QueryClientProvider>
    );

    await user.click(await screen.findByText('Aarav Kulkarni'));
    await user.click(
      await screen.findByRole('button', { name: 'Permanently delete lead' })
    );
    await waitFor(() => expect(leadsApi.deleteLead).toHaveBeenCalledWith(savedLead.id));
    expect(confirmSpy).toHaveBeenCalledWith(
      expect.stringContaining('may appear again in future searches')
    );
    confirmSpy.mockRestore();
  });
});
