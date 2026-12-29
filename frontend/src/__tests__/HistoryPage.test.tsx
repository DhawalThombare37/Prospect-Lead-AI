import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { deleteSearchJob, fetchSearchHistory } from '../api/searches';
import { HistoryPage } from '../pages/HistoryPage';

vi.mock('../api/searches', () => ({
  deleteSearchJob: vi.fn().mockResolvedValue(undefined),
  fetchSearchHistory: vi.fn().mockResolvedValue([
    {
      id: 12,
      raw_query: 'Find CTOs in Pune',
      parsed_filters: null,
      provider: 'github',
      status: 'completed',
      progress_pct: 100,
      current_step: 'completed',
      total_found: 2,
      clarifying_questions: null,
      error_message: null,
      created_at: '2026-12-27T08:00:00Z',
      completed_at: '2026-12-27T08:01:00Z',
    },
  ]),
}));

describe('HistoryPage', () => {
  it('confirms before deleting a search and preserves saved leads notice', async () => {
    const user = userEvent.setup();
    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
    const confirmSpy = vi.spyOn(window, 'confirm').mockReturnValue(true);

    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <HistoryPage />
        </MemoryRouter>
      </QueryClientProvider>
    );

    await user.click(await screen.findByRole('button', { name: 'Delete search 12' }));

    expect(confirmSpy).toHaveBeenCalledWith(
      'Delete this search from history? Saved leads will remain in your Leads list.'
    );
    await waitFor(() =>
      expect(deleteSearchJob).toHaveBeenCalledWith(12, expect.any(Object))
    );

    confirmSpy.mockRestore();
    expect(fetchSearchHistory).toHaveBeenCalled();
  });
});
