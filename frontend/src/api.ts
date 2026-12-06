export type Status = 'pending' | 'online' | 'offline'

export interface Service {
  id: string
  name: string
  status: Status
  consecutive_failures: number
  last_checked_at: string | null
  last_latency_ms: number | null
  last_http_status: number | null
  recent: boolean[]
}

export interface Check {
  checked_at: string
  latency_ms: number
  ok: boolean
  http_status: number | null
  error_kind: 'timeout' | 'network' | 'http' | null
}

export interface Incident {
  id: number
  service_id: string
  service_name: string
  opened_at: string
  closed_at: string | null
}

export interface DemoState {
  online: boolean
}

export interface Dashboard {
  observed_at: string
  interval_seconds: number
  failure_threshold: number
  services: Service[]
  metrics: { samples: number; uptime: number | null; p95_ms: number | null }
  incidents: Incident[]
  demo: DemoState | null
}

async function request<T>(url: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(url, { cache: 'no-store', ...options })
  if (!response.ok) throw new Error(`HTTP ${response.status}`)
  return response.json() as Promise<T>
}

export function readDashboard(signal: AbortSignal) {
  return request<Dashboard>('/api/dashboard', { signal })
}

export function readHistory(id: string, signal: AbortSignal) {
  return request<Check[]>(`/api/services/${encodeURIComponent(id)}/checks?limit=60`, { signal })
}

export function updateDemo(online: boolean) {
  return request<DemoState>('/api/demo', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ online }),
    signal: AbortSignal.timeout(5000),
  })
}
