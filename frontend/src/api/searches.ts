import { apiClient } from './client';
import type { QueryParseResponse, SearchFilters, SearchJob } from '../types';

export async function parseQueryPreview(
  query: string,
  limit = 25
): Promise<QueryParseResponse> {
  const { data } = await apiClient.post<QueryParseResponse>('/searches/parse', {
    query,
    limit,
  });
  return data;
}

export async function createSearchJob(payload: {
  query: string;
  offer_context?: string;
  provider: string;
  limit: number;
  parsed_filters?: SearchFilters | null;
  enrich?: boolean;
}): Promise<{ job_id: number; job: SearchJob }> {
  const { data } = await apiClient.post<{ job_id: number; job: SearchJob }>(
    '/searches',
    payload
  );
  return data;
}

export async function fetchSearchJob(jobId: number): Promise<SearchJob> {
  const { data } = await apiClient.get<SearchJob>(`/searches/${jobId}`);
  return data;
}

export async function fetchSearchHistory(): Promise<SearchJob[]> {
  const { data } = await apiClient.get<SearchJob[]>('/searches');
  return data;
}

export async function deleteSearchJob(jobId: number): Promise<void> {
  await apiClient.delete(`/searches/${jobId}`);
}
