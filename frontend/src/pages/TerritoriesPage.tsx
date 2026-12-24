import { useMemo, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Card, Col, Row, Select, Spin, Table } from 'antd'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api, useIndicators } from '../api/client'
import ChoroplethMap, { MapLegend } from '../components/ChoroplethMap'

const DEFAULT_INDICATORS = [
  'DEM.BIRTH',
  'DEM.DEATH',
  'DEM.NATURAL',
  'DEM.INFANT',
  'DEM.CHILD17',
  'MORT.CVD',
  'MORT.RESP',
  'MORT.INJURY',
  'MORB.GEN',
  'MORB.PRIM',
]

export default function TerritoriesPage() {
  const [params] = useSearchParams()
  const year = Number(params.get('year') ?? 2024)
  const navigate = useNavigate()
  const { data: indicators } = useIndicators()
  const [indicator, setIndicator] = useState('MORT.CVD')

  const { data, isLoading } = useQuery({
    queryKey: ['ranking', indicator, year],
    queryFn: () => api.ranking(indicator, year),
  })

  const meta = indicators?.items.find((i) => i.code === indicator)
  const invert = meta?.better_direction === 'down'

  const options = useMemo(() => {
    const items = indicators?.items ?? []
    const main = items.filter((i) => DEFAULT_INDICATORS.includes(i.code))
    const rest = items.filter((i) => !DEFAULT_INDICATORS.includes(i.code))
    return [...main, ...rest].map((i) => ({ value: i.code, label: `${i.name} (${i.unit})` }))
  }, [indicators])

  return (
    <div>
      <Select
        value={indicator}
        onChange={setIndicator}
        showSearch
        optionFilterProp="label"
        style={{ width: 460, marginBottom: 16 }}
        options={options}
      />
      {isLoading ? (
        <Spin size="large" style={{ display: 'block', margin: '80px auto' }} />
      ) : (
        <Row gutter={16}>
          <Col xs={24} lg={14}>
            <Card
              size="small"
              title={`Карта: ${meta?.name ?? indicator}, ${year} г.`}
              extra={<MapLegend invert={invert} />}
            >
              <ChoroplethMap
                ranking={data?.items ?? []}
                invert={invert}
                onSelect={(code) => navigate(`/territories/${code}?${params.toString()}`)}
              />
            </Card>
          </Col>
          <Col xs={24} lg={10}>
            <Card size="small" title={`Рейтинг территорий, ${year} г.`}>
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={(data?.items ?? []).slice(0, 10)} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis type="number" />
                  <YAxis type="category" dataKey="name" width={110} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="value" fill="#1677ff" />
                </BarChart>
              </ResponsiveContainer>
              <Table
                size="small"
                rowKey="code"
                pagination={{ pageSize: 12, size: 'small' }}
                dataSource={data?.items ?? []}
                onRow={(r) => ({
                  onClick: () => navigate(`/territories/${r.code}?${params.toString()}`),
                  style: { cursor: 'pointer' },
                })}
                columns={[
                  { title: '#', dataIndex: 'rank', width: 44 },
                  { title: 'Территория', dataIndex: 'name' },
                  {
                    title: meta?.unit ?? 'Значение',
                    dataIndex: 'value',
                    align: 'right',
                    render: (v: number) => v.toFixed(1),
                  },
                ]}
              />
            </Card>
          </Col>
        </Row>
      )}
    </div>
  )
}
