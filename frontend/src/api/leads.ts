import { apiClient } from './client';
import type { Lead, LeadDetail, LeadListResponse, LeadNote, LeadStatus } from '../types';

export interface LeadsQueryParams {
  page?: number;
  page_size?: number;
  status?: LeadStatus | '';
  min_score?: number | '';
  search?: string;
  search_job_id?: number;
  source?: string;
  sort?: string;
}

export async function fetchLeadSources(): Promise<string[]> {
  const { data } = await apiClient.get<string[]>('/leads/sources');
  return data;
}

export async function fetchLeads(params: LeadsQueryParams): Promise<LeadListResponse> {
  const cleanParams: Record<string, string | number> = {};
  if (params.page) cleanParams.page = params.page;
  if (params.page_size) cleanParams.page_size = params.page_size;
  if (params.status) cleanParams.status = params.status;
  if (params.min_score !== '' && params.min_score !== undefined) {
    cleanParams.min_score = params.min_score;
  }
  if (params.search) cleanParams.search = params.search;
  if (params.search_job_id) cleanParams.search_job_id = params.search_job_id;
  if (params.source) cleanParams.source = params.source;
  if (params.sort) cleanParams.sort = params.sort;

  const { data } = await apiClient.get<LeadListResponse>('/leads', {
    params: cleanParams,
  });
  return data;
}

export async function fetchLeadDetail(leadId: number): Promise<LeadDetail> {
  const { data } = await apiClient.get<LeadDetail>(`/leads/${leadId}`);
  return data;
}

export async function updateLeadStatus(
  leadId: number,
  status: LeadStatus
): Promise<Lead> {
  const { data } = await apiClient.patch<Lead>(`/leads/${leadId}`, { status });
  return data;
}

export async function bulkUpdateLeadStatus(
  leadIds: number[],
  status: LeadStatus
): Promise<{ updated: number }> {
  const { data } = await apiClient.patch<{ updated: number }>('/leads/bulk-status', {
    lead_ids: leadIds,
    status,
  });
  return data;
}

export async function addLeadNote(leadId: number, note: string): Promise<LeadNote> {
  const { data } = await apiClient.post<LeadNote>(`/leads/${leadId}/notes`, { note });
  return data;
}

export async function deleteLeadNote(leadId: number, noteId: number): Promise<void> {
  await apiClient.delete(`/leads/${leadId}/notes/${noteId}`);
}

export async function deleteLead(leadId: number): Promise<void> {
  await apiClient.delete(`/leads/${leadId}`);
}

export async function deleteSelectedLeads(
  leadIds: number[]
): Promise<{ deleted: number }> {
  const { data } = await apiClient.post<{ deleted: number }>('/leads/bulk-delete', {
    lead_ids: leadIds,
  });
  return data;
}

export async function deleteAllLeads(): Promise<{ deleted: number }> {
  const { data } = await apiClient.delete<{ deleted: number }>('/leads');
  return data;
}

export async function exportLeadsFile(
  format: 'csv' | 'xlsx',
  params: LeadsQueryParams
): Promise<void> {
  const cleanParams: Record<string, string | number> = { format };
  if (params.status) cleanParams.status = params.status;
  if (params.min_score !== '' && params.min_score !== undefined) {
    cleanParams.min_score = params.min_score;
  }
  if (params.search) cleanParams.search = params.search;
  if (params.search_job_id) cleanParams.search_job_id = params.search_job_id;
  if (params.source) cleanParams.source = params.source;

  const response = await apiClient.get('/leads/export', {
    params: cleanParams,
    responseType: 'blob',
  });
  const blobUrl = window.URL.createObjectURL(new Blob([response.data]));
  const link = document.createElement('a');
  link.href = blobUrl;
  link.setAttribute('download', `leads.${format}`);
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(blobUrl);
}

export async function importCsvFile(
  file: File,
  targetQuery: string
): Promise<{ imported_count: number; skipped_count: number }> {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('target_query', targetQuery);
  formData.append('enrich', 'true');
  const { data } = await apiClient.post('/import/csv', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
}
