import { useMemo, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Card, Col, Row, Select, Spin, Table, Typography } from 'antd'
import { useSearchParams } from 'react-router-dom'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { api, useIndicators } from '../api/client'
import type { IndexItem } from '../api/client'

const PALETTE = [
  '#1677ff', '#f5222d', '#fa8c16', '#52c41a', '#722ed1', '#13c2c2',
  '#eb2f96', '#faad14', '#a0d911', '#2f54eb', '#8c8c8c', '#5b8c00',
]

export default function AnalyticsPage() {
  const [params] = useSearchParams()
  const year = Number(params.get('year') ?? 2024)
  const { data: indicators } = useIndicators()
  const [forecastInd, setForecastInd] = useState('DEM.BIRTH')

  const mortality = useQuery({
    queryKey: ['structure', 'mortality', year],
    queryFn: () => api.structure(year, 'mortality'),
  })
  const morbidity = useQuery({
    queryKey: ['structure', 'morbidity', year],
    queryFn: () => api.structure(year, 'morbidity'),
  })
  const forecast = useQuery({
    queryKey: ['forecast', forecastInd],
    queryFn: () => api.forecast(forecastInd, 'UDM', 3),
  })
  const healthIndex = useQuery({
    queryKey: ['health-index', year],
    queryFn: () => api.healthIndex(year),
  })

  const forecastData = useMemo(() => {
    if (!forecast.data) return [] as { year: number; факт: number | null; прогноз: number | null }[]
    const hist: { year: number; факт: number | null; прогноз: number | null }[] =
      forecast.data.history.map((p) => ({ year: p.year, факт: p.value, прогноз: null }))
    const last = forecast.data.history[forecast.data.history.length - 1]
    const fc: { year: number; факт: number | null; прогноз: number | null }[] =
      forecast.data.forecast.map((p) => ({ year: p.year, факт: null, прогноз: p.value }))
    if (fc.length && last) fc.unshift({ year: last.year, факт: last.value, прогноз: last.value })
    return [...hist, ...fc]
  }, [forecast.data])

  return (
    <Row gutter={[16, 16]}>
      <Col xs={24} lg={12}>
        <Card size="small" title={`Структура смертности, ${year} г. (%)`}>
          {mortality.isLoading ? (
            <Spin />
          ) : (
            <ResponsiveContainer width="100%" height={360}>
              <PieChart>
                <Pie
                  data={mortality.data?.items.slice(0, 10) ?? []}
                  dataKey="value"
                  nameKey="name"
                  innerRadius={60}
                  outerRadius={120}
                  labelLine={false}
                >
                  {(mortality.data?.items ?? []).slice(0, 10).map((_, i) => (
                    <Cell key={i} fill={PALETTE[i % PALETTE.length]} />
                  ))}
                </Pie>
                <Tooltip formatter={(v: number) => `${v}%`} />
                <Legend layout="vertical" align="right" verticalAlign="middle" />
              </PieChart>
            </ResponsiveContainer>
          )}
        </Card>
      </Col>
      <Col xs={24} lg={12}>
        <Card size="small" title={`Заболеваемость по классам, ${year} г. (на 1000)`}>
          {morbidity.isLoading ? (
            <Spin />
          ) : (
            <ResponsiveContainer width="100%" height={360}>
              <BarChart
                data={(morbidity.data?.items ?? []).slice(0, 13)}
                margin={{ bottom: 80 }}
              >
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" angle={-45} textAnchor="end" tick={{ fontSize: 10 }} interval={0} />
                <YAxis />
                <Tooltip />
                <Bar dataKey="value" fill="#1677ff" />
              </BarChart>
            </ResponsiveContainer>
          )}
        </Card>
      </Col>
      <Col span={24}>
        <Card size="small" title={`Интегральный индекс здоровья территорий, ${year} г.`}>
          {healthIndex.isLoading ? (
            <Spin />
          ) : (
            <>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={healthIndex.data?.items ?? []}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="name" angle={-45} textAnchor="end" tick={{ fontSize: 10 }} interval={0} />
                  <YAxis domain={[0, 100]} />
                  <Tooltip />
                  <Bar dataKey="index" fill="#52c41a" />
                </BarChart>
              </ResponsiveContainer>
              <Table
                size="small"
                rowKey="code"
                pagination={false}
                dataSource={healthIndex.data?.items ?? []}
                style={{ marginTop: 12 }}
                columns={[
                  { title: '#', dataIndex: 'rank', width: 44 },
                  { title: 'Территория', dataIndex: 'name' },
                  { title: 'Индекс', dataIndex: 'index', align: 'right' },
                  {
                    title: 'Демография',
                    align: 'right',
                    render: (_: unknown, r: IndexItem) => r.subindexes.demography ?? '—',
                  },
                  {
                    title: 'Смертность',
                    align: 'right',
                    render: (_: unknown, r: IndexItem) => r.subindexes.mortality ?? '—',
                  },
                  {
                    title: 'Заболеваемость',
                    align: 'right',
                    render: (_: unknown, r: IndexItem) => r.subindexes.morbidity ?? '—',
                  },
                ]}
              />
              <Typography.Paragraph type="secondary" style={{ fontSize: 12, marginTop: 8 }}>
                {healthIndex.data?.method}. 100 — лучшая территория по показателю.
              </Typography.Paragraph>
            </>
          )}
        </Card>
      </Col>
      <Col span={24}>
        <Card
          size="small"
          title="Краткосрочный прогноз (линейный тренд, Удмуртия)"
          extra={
            <Select
              value={forecastInd}
              onChange={setForecastInd}
              showSearch
              optionFilterProp="label"
              style={{ width: 380 }}
              options={(indicators?.items ?? [])
                .filter((i) => ['demography', 'mortality', 'morbidity'].includes(i.section))
                .map((i) => ({ value: i.code, label: `${i.name} (${i.unit})` }))}
            />
          }
        >
          {forecast.isLoading ? (
            <Spin />
          ) : (
            <ResponsiveContainer width="100%" height={320}>
              <LineChart data={forecastData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="year" />
                <YAxis domain={['auto', 'auto']} />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="факт" stroke="#1677ff" strokeWidth={2} connectNulls />
                <Line type="monotone" dataKey="прогноз" stroke="#f5222d" strokeDasharray="6 4" strokeWidth={2} connectNulls />
              </LineChart>
            </ResponsiveContainer>
          )}
          <div style={{ fontSize: 12, color: '#8c8c8c' }}>
            {forecast.data &&
              `Метод: линейный тренд по ${forecast.data.history.length} годам; RMSE ретроспективы: ${forecast.data.rmse}; наклон: ${forecast.data.slope_per_year}/год.`}
          </div>
        </Card>
      </Col>
    </Row>
  )
}
