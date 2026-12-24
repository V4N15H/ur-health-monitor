import { useQuery } from '@tanstack/react-query'
import { Card, Spin, Table, Tag, Typography } from 'antd'
import { useParams, useSearchParams } from 'react-router-dom'
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { api } from '../api/client'

export default function ProfilePage() {
  const { code = 'UDM' } = useParams()
  const [params] = useSearchParams()
  const year = Number(params.get('year') ?? 2024)

  const { data, isLoading } = useQuery({
    queryKey: ['profile', code, year],
    queryFn: () => api.profile(code, year),
  })

  const { data: trend } = useQuery({
    queryKey: ['profile-trend', code],
    queryFn: () => api.compare('DEM.BIRTH', [code, 'UDM']),
  })

  if (isLoading) return <Spin size="large" style={{ display: 'block', margin: '80px auto' }} />
  if (!data) return null

  const trendData = (trend?.series[code] ?? []).map((p) => ({
    year: p.year,
    [code]: p.value,
    UDM: trend?.series['UDM']?.find((q) => q.year === p.year)?.value ?? null,
  }))

  return (
    <div>
      <Typography.Title level={4}>
        Профиль территории: {data.territory.name}, {year} г.
      </Typography.Title>
      <Card size="small" style={{ marginBottom: 16 }}>
        <Table
          size="small"
          rowKey="code"
          pagination={false}
          dataSource={data.kpis}
          columns={[
            { title: 'Показатель', dataIndex: 'name' },
            { title: 'Единица', dataIndex: 'unit', width: 140 },
            {
              title: `${year} г.`,
              dataIndex: 'value',
              align: 'right',
              render: (v: number | null) => (v === null ? '—' : v.toFixed(1)),
            },
            {
              title: 'Δ к прошлому году',
              dataIndex: 'delta',
              align: 'right',
              render: (v: number | undefined) =>
                v === undefined || v === null ? '—' : `${v > 0 ? '+' : ''}${v}`,
            },
            {
              title: 'Удмуртия',
              dataIndex: 'rf_value',
              align: 'right',
              render: (_: unknown, r) => {
                const udm = data.kpis.find((k) => k.code === r.code)
                return udm?.rf_value ?? '—'
              },
            },
            {
              title: 'Место',
              key: 'rank',
              width: 110,
              render: (_: unknown, r) =>
                r.rank ? (
                  <Tag color={r.rank <= 5 ? 'green' : r.rank >= (r.rank_total ?? 30) - 4 ? 'red' : 'default'}>
                    {r.rank} из {r.rank_total}
                  </Tag>
                ) : (
                  '—'
                ),
            },
          ]}
        />
      </Card>
      <Card size="small" title="Рождаемость: территория и Удмуртия, 2015–2024">
        <ResponsiveContainer width="100%" height={280}>
          <LineChart data={trendData}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="year" />
            <YAxis domain={['auto', 'auto']} />
            <Tooltip />
            <Legend />
            <Line type="monotone" dataKey={code} stroke="#1677ff" strokeWidth={2} connectNulls />
            <Line type="monotone" dataKey="UDM" stroke="#8c8c8c" strokeDasharray="5 5" connectNulls />
          </LineChart>
        </ResponsiveContainer>
      </Card>
    </div>
  )
}
