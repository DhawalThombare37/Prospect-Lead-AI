export type LeadStatus = 'new' | 'contacted' | 'replied' | 'qualified' | 'rejected';

export type SearchJobStatus =
  | 'pending'
  | 'running'
  | 'needs_clarification'
  | 'completed'
  | 'failed';

export interface SearchFilters {
  job_titles: string[];
  seniority: string[];
  industries: string[];
  company_size_min: number | null;
  company_size_max: number | null;
  locations: string[];
  keywords: string[];
  exclude_keywords: string[];
  limit: number;
}

export interface QueryParseResponse {
  filters: SearchFilters;
  is_ambiguous: boolean;
  clarifying_questions: string[];
}

export interface SearchJob {
  id: number;
  raw_query: string;
  parsed_filters: SearchFilters | null;
  provider: string;
  status: SearchJobStatus;
  progress_pct: number;
  current_step: string;
  total_found: number;
  clarifying_questions: string[] | null;
  error_message: string | null;
  created_at: string;
  completed_at: string | null;
}

export interface LeadNote {
  id: number;
  lead_id: number;
  note: string;
  created_at: string;
}

export interface Lead {
  id: number;
  search_job_id: number | null;
  full_name: string;
  job_title: string | null;
  company: string | null;
  company_size: string | null;
  industry: string | null;
  location: string | null;
  linkedin_url: string | null;
  email: string | null;
  phone: string | null;
  company_summary: string | null;
  score: number;
  score_reason: string | null;
  outreach_opener: string | null;
  source: string;
  status: LeadStatus;
  created_at: string;
}

export interface LeadDetail extends Lead {
  notes: LeadNote[];
  fit_analysis: string | null;
  conversation_angle: string | null;
}

export interface LeadListResponse {
  items: Lead[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface ProviderInfo {
  name: string;
  display_name: string;
  description: string;
  requires_api_key: boolean;
  is_free: boolean;
  configured: boolean;
}

export interface ProviderKey {
  provider_name: string;
  masked_key: string;
  updated_at: string;
}

export interface SuppressionEntry {
  id: number;
  email: string | null;
  linkedin_url: string | null;
  created_at: string;
}
