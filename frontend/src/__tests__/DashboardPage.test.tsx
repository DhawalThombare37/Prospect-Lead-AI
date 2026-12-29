import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { createSearchJob } from '../api/searches';
import { DashboardPage } from '../pages/DashboardPage';

vi.mock('../api/settings', () => ({
  fetchProviders: vi.fn().mockResolvedValue([]),
}));

vi.mock('../api/searches', () => ({
  createSearchJob: vi.fn().mockResolvedValue({ job_id: 1, job: {} }),
  fetchSearchJob: vi.fn().mockResolvedValue({ status: 'completed' }),
  parseQueryPreview: vi.fn(),
}));

describe('DashboardPage', () => {
  it('allows replacing the default max-leads value', async () => {
    const user = userEvent.setup();
    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });

    render(
      <QueryClientProvider client={queryClient}>
        <DashboardPage />
      </QueryClientProvider>
    );

    const limitInput = screen.getByRole('spinbutton', { name: 'Max Leads' });
    await user.clear(limitInput);
    expect(limitInput).toHaveValue(null);

    await user.type(limitInput, '40');
    expect(limitInput).toHaveValue(40);
  });

  it('sends the optional offer context with the search job', async () => {
    const user = userEvent.setup();
    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });

    render(
      <QueryClientProvider client={queryClient}>
        <DashboardPage />
      </QueryClientProvider>
    );

    await user.type(
      screen.getByLabelText('What are you offering? (optional)'),
      'An AI workflow assistant for engineering teams'
    );
    await user.click(screen.getByRole('button', { name: 'Run AI Lead Search' }));

    expect(createSearchJob).toHaveBeenCalledWith(
      expect.objectContaining({
        offer_context: 'An AI workflow assistant for engineering teams',
      })
    );
  });
});
