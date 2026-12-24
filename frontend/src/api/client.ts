import { useQuery } from '@tanstack/react-query'

export interface Territory {
  code: string
  name: string
  short_name: string | null
  kind: 'city' | 'district' | 'region' | 'okrug' | 'country' | 'aggregate'
  is_aggregate: number
  sort_order: number
}

export interface Indicator {
  code: string
  name: string
  section: string
  icd_class: string | null
  measure_type: string
  unit: string
  better_direction: 'up' | 'down' | 'neutral'
}

export interface FactPoint {
  year: number
  value: number | null
  value_status: string
  unit: string
}

export interface Kpi {
  code: string
  name: string
  section: string
  unit: string
  age: string
  sex: string
  year: number
  value: number | null
  prev_value: number | null
  delta?: number
  delta_pct?: number | null
  rf_value: number | null
  pfo_value: number | null
  better_direction: string
  status: 'better' | 'worse' | 'same' | 'ok' | 'no_data'
  threshold_status?: 'green' | 'yellow' | 'red' | null
  rank?: number | null
  rank_total?: number
}

export interface RankItem {
  rank: number
  code: string
  name: string
  kind: string
  value: number
}

export interface Forecast {
  indicator: string
  territory: string
  method: string
  slope_per_year: number
  rmse: number
  history: { year: number; value: number }[]
  forecast: { year: number; value: number }[]
}

export interface StructureItem {
  code: string
  name: string
  value: number
}

async function get<T>(path: string, params?: Record<string, string | number | undefined>): Promise<T> {
  const qs = params
    ? '?' +
      new URLSearchParams(
        Object.entries(params)
          .filter(([, v]) => v !== undefined && v !== '')
          .map(([k, v]) => [k, String(v)]),
      ).toString()
    : ''
  const r = await fetch(`${path}${qs}`)
  if (!r.ok) {
    const text = await r.text()
    throw new Error(`${r.status}: ${text}`)
  }
  return r.json() as Promise<T>
}

export const api = {
  territories: () => get<{ items: Territory[] }>('/api/meta/territories'),
  indicators: (section?: string) => get<{ items: Indicator[] }>('/api/meta/indicators', { section }),
  periods: () => get<{ years: number[] }>('/api/meta/periods'),
  facts: (p: { indicator: string; territory: string; age?: string; sex?: string; year_from?: number; year_to?: number }) =>
    get<{ series: FactPoint[] }>('/api/facts', p),
  dashboard: (year: number, territory: string) =>
    get<{ year: number; territory: string; kpis: Kpi[] }>('/api/dashboard', { year, territory }),
  ranking: (indicator: string, year: number, age = 'all', sex = 'all') =>
    get<{ items: RankItem[] }>('/api/ranking', { indicator, year, age, sex }),
  profile: (code: string, year: number) =>
    get<{ territory: Territory; year: number; kpis: Kpi[] }>(`/api/territories/${code}/profile`, { year }),
  compare: (indicator: string, territories: string[], age = 'all', sex = 'all') =>
    get<{ series: Record<string, FactPoint[]> }>('/api/compare', {
      indicator,
      territories: territories.join(','),
      age,
      sex,
    }),
  forecast: (indicator: string, territory: string, ahead: number) =>
    get<Forecast>('/api/forecast', { indicator, territory, ahead }),
  structure: (year: number, kind: 'mortality' | 'morbidity') =>
    get<{ items: StructureItem[] }>('/api/structure', { year, kind }),
  healthIndex: (year: number) =>
    get<{ year: number; method: string; items: IndexItem[] }>('/api/index', { year }),
}

export interface IndexItem {
  code: string
  name: string
  index: number | null
  rank: number
  subindexes: Record<'demography' | 'mortality' | 'morbidity', number | null>
}

export function useTerritories() {
  return useQuery({ queryKey: ['territories'], queryFn: api.territories, staleTime: Infinity })
}

export function useIndicators() {
  return useQuery({ queryKey: ['indicators'], queryFn: () => api.indicators(), staleTime: Infinity })
}

export function usePeriods() {
  return useQuery({ queryKey: ['periods'], queryFn: api.periods, staleTime: Infinity })
}

export function useFilters() {
  const params = new URLSearchParams(window.location.search)
  return {
    year: Number(params.get('year') ?? 2024),
    territory: params.get('territory') ?? 'UDM',
    age: params.get('age') ?? 'all',
  }
}
