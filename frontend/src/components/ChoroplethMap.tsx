import { useEffect, useMemo, useRef } from 'react'
import { useQuery } from '@tanstack/react-query'
import L from 'leaflet'
import { GeoJSON, MapContainer, useMap } from 'react-leaflet'
import type { FeatureCollection } from 'geojson'
import type { RankItem } from '../api/client'

const COLORS = ['#f7fbff', '#c6dbef', '#6baed6', '#2171b5', '#08306b']
const NO_DATA = '#d9d9d9'

function quantileBreaks(values: number[], n: number): number[] {
  const sorted = [...values].sort((a, b) => a - b)
  const breaks: number[] = []
  for (let i = 1; i < n; i++) {
    breaks.push(sorted[Math.floor((i / n) * (sorted.length - 1))])
  }
  return breaks
}

function FitBounds({ data }: { data: FeatureCollection }) {
  const map = useMap()
  useEffect(() => {
    const layer = L.geoJSON(data as never)
    map.fitBounds(layer.getBounds(), { padding: [10, 10] })
  }, [data, map])
  return null
}

export default function ChoroplethMap({
  ranking,
  invert,
  onSelect,
}: {
  ranking: RankItem[]
  invert: boolean
  onSelect: (code: string) => void
}) {
  const { data: geo } = useQuery<FeatureCollection>({
    queryKey: ['geojson'],
    queryFn: () => fetch('/geo/udmurtia_municipalities.geojson').then((r) => r.json()),
    staleTime: Infinity,
  })

  const byCode = useMemo(() => new Map(ranking.map((r) => [r.code, r])), [ranking])
  const breaks = useMemo(
    () => quantileBreaks(ranking.map((r) => r.value), COLORS.length),
    [ranking],
  )
  const geoKey = useRef(0)
  geoKey.current += 1

  if (!geo) return null

  const colorOf = (value: number | undefined) => {
    if (value === undefined) return NO_DATA
    let idx = breaks.findIndex((b) => value <= b)
    if (idx === -1) idx = COLORS.length - 1
    if (invert) idx = COLORS.length - 1 - idx
    return COLORS[idx]
  }

  return (
    <MapContainer center={[56.9, 52.9]} zoom={7} scrollWheelZoom style={{ height: 520 }}>
      <FitBounds data={geo} />
      <GeoJSON
        key={geoKey.current}
        data={geo}
        style={(feature) => {
          const code = feature?.properties?.code as string
          const item = byCode.get(code)
          return {
            fillColor: colorOf(item?.value),
            fillOpacity: 0.85,
            color: '#555',
            weight: 1,
          }
        }}
        onEachFeature={(feature, layer) => {
          const code = feature.properties?.code as string
          const item = byCode.get(code)
          layer.bindTooltip(
            item
              ? `${feature.properties?.name}: ${item.value} (место ${item.rank} из ${ranking.length})`
              : `${feature.properties?.name}: нет данных`,
          )
          layer.on('click', () => onSelect(code))
        }}
      />
    </MapContainer>
  )
}

export function MapLegend({ invert }: { invert: boolean }) {
  const colors = invert ? [...COLORS].reverse() : COLORS
  return (
    <div style={{ display: 'flex', gap: 4, alignItems: 'center', fontSize: 12 }}>
      <span>меньше</span>
      {colors.map((c) => (
        <span key={c} style={{ width: 22, height: 12, background: c, display: 'inline-block' }} />
      ))}
      <span>больше</span>
      <span style={{ width: 22, height: 12, background: NO_DATA, display: 'inline-block', marginLeft: 12 }} />
      <span>нет данных</span>
    </div>
  )
}
