import { apiClient } from './client';
import type { ProviderInfo, ProviderKey, SuppressionEntry } from '../types';

export async function fetchProviders(): Promise<ProviderInfo[]> {
  const { data } = await apiClient.get<ProviderInfo[]>('/providers');
  return data;
}

export async function fetchProviderKeys(): Promise<ProviderKey[]> {
  const { data } = await apiClient.get<ProviderKey[]>('/settings/provider-keys');
  return data;
}

export async function saveProviderKey(
  provider_name: string,
  api_key: string
): Promise<ProviderKey> {
  const { data } = await apiClient.put<ProviderKey>('/settings/provider-keys', {
    provider_name,
    api_key,
  });
  return data;
}

export async function deleteProviderKey(providerName: string): Promise<void> {
  await apiClient.delete(`/settings/provider-keys/${providerName}`);
}

export async function fetchSuppressionList(): Promise<SuppressionEntry[]> {
  const { data } = await apiClient.get<SuppressionEntry[]>('/settings/suppression');
  return data;
}

export async function addSuppressionEntry(payload: {
  email?: string;
  linkedin_url?: string;
}): Promise<SuppressionEntry> {
  const { data } = await apiClient.post<SuppressionEntry>(
    '/settings/suppression',
    payload
  );
  return data;
}

export async function deleteSuppressionEntry(entryId: number): Promise<void> {
  await apiClient.delete(`/settings/suppression/${entryId}`);
}
