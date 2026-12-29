import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { FilterPreviewEditor } from '../components/FilterPreviewEditor';
import type { SearchFilters } from '../types';

const baseFilters: SearchFilters = {
  job_titles: ['CTO'],
  seniority: ['C-Level'],
  industries: ['SaaS'],
  company_size_min: 50,
  company_size_max: 200,
  locations: ['Pune'],
  keywords: ['startup'],
  exclude_keywords: [],
  limit: 25,
};

describe('FilterPreviewEditor', () => {
  it('renders clarifying questions and propagates edited job titles', async () => {
    const user = userEvent.setup();
    const handleChange = vi.fn();

    render(
      <FilterPreviewEditor
        filters={baseFilters}
        clarifyingQuestions={['Which region do you prefer?']}
        onChange={handleChange}
      />
    );

    expect(screen.getByText('Which region do you prefer?')).toBeInTheDocument();

    const titlesInput = screen.getByLabelText('Job Titles');
    await user.clear(titlesInput);
    await user.type(titlesInput, 'CTO, VP Engineering');

    expect(handleChange).toHaveBeenCalled();
  });
});
