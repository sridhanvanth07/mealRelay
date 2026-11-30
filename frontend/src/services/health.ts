import { api } from './api'

export type HealthResponse = { status: 'ok'; database: 'connected' }

export async function getHealth(signal?: AbortSignal) {
  const response = await api.get<HealthResponse>('/health', { signal })
  return response.data
}
