import { useMemo, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Button, Card, Select, Space, Spin, Table, Typography } from 'antd'
import { DownloadOutlined } from '@ant-design/icons'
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
import { api, useIndicators, useTerritories } from '../api/client'

const PALETTE = ['#1677ff', '#f5222d', '#fa8c16', '#52c41a', '#722ed1', '#13c2c2']

export default function DynamicsPage() {
  const { data: indicators } = useIndicators()
  const { data: territories } = useTerritories()
  const [indicator, setIndicator] = useState('DEM.BIRTH')
  const [selected, setSelected] = useState<string[]>(['UDM', 'IZHEVSK', 'RF'])
  const [age, setAge] = useState('all')

  const { data, isLoading } = useQuery({
    queryKey: ['compare', indicator, selected, age],
    queryFn: () => api.compare(indicator, selected, age),
    enabled: selected.length > 0,
  })

  const chartData = useMemo(() => {
    if (!data) return [] as { year: number; [k: string]: number | null }[]
    const byYear = new Map<number, { year: number; [k: string]: number | null }>()
    for (const code of selected) {
      for (const p of data.series[code] ?? []) {
        const row = byYear.get(p.year) ?? { year: p.year }
        row[code] = p.value
        byYear.set(p.year, row)
      }
    }
    return [...byYear.values()].sort((a, b) => a.year - b.year)
  }, [data, selected])

  const indMeta = indicators?.items.find((i) => i.code === indicator)
  const nameOf = (code: string) =>
    territories?.items.find((t) => t.code === code)?.name ?? code

  const tableRows = useMemo(() => {
    const years = new Set<number>()
    selected.forEach((c) => (data?.series[c] ?? []).forEach((p) => years.add(p.year)))
    return [...years].sort().map((year) => {
      const row: Record<string, number | null> = { year }
      selected.forEach((c) => {
        row[c] = data?.series[c]?.find((p) => p.year === year)?.value ?? null
      })
      return row
    })
  }, [data, selected])

  return (
    <div>
      <Space wrap style={{ marginBottom: 16 }}>
        <Select
          value={indicator}
          onChange={setIndicator}
          showSearch
          optionFilterProp="label"
          style={{ width: 420 }}
          options={(indicators?.items ?? []).map((i) => ({
            value: i.code,
            label: `${i.name} (${i.unit})`,
          }))}
        />
        <Select
          mode="multiple"
          value={selected}
          onChange={setSelected}
          showSearch
          optionFilterProp="label"
          style={{ minWidth: 420 }}
          maxCount={6}
          options={(territories?.items ?? []).map((t) => ({ value: t.code, label: t.name }))}
        />
        <Select
          value={age}
          onChange={setAge}
          style={{ width: 180 }}
          options={[
            { value: 'all', label: 'Все население' },
            { value: 'adult', label: 'Взрослые 18+' },
            { value: 'ch17', label: 'Дети 0–17' },
            { value: 'ch14', label: 'Дети 0–14' },
            { value: 'teen', label: 'Подростки 15–17' },
          ]}
        />
        <Button
          icon={<DownloadOutlined />}
          href={`/api/export.xlsx?indicator=${indicator}&territories=${selected.join(',')}&age=${age}`}
        >
          Excel
        </Button>
      </Space>

      <Card title={indMeta ? `${indMeta.name}, ${indMeta.unit}` : indicator}>
        {isLoading ? (
          <Spin />
        ) : (
          <ResponsiveContainer width="100%" height={380}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="year" />
              <YAxis domain={['auto', 'auto']} />
              <Tooltip />
              <Legend formatter={(code: string) => nameOf(code)} />
              {selected.map((code, i) => (
                <Line
                  key={code}
                  type="monotone"
                  dataKey={code}
                  stroke={PALETTE[i % PALETTE.length]}
                  strokeWidth={2}
                  dot={{ r: 2 }}
                  connectNulls
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        )}
      </Card>

      <Table
        style={{ marginTop: 16 }}
        size="small"
        rowKey="year"
        pagination={false}
        dataSource={tableRows}
        columns={[
          { title: 'Год', dataIndex: 'year', key: 'year' },
          ...selected.map((c) => ({
            title: nameOf(c),
            dataIndex: c,
            key: c,
            render: (v: number | null) => (v === null ? '—' : v.toFixed(1)),
          })),
        ]}
      />
      <Typography.Paragraph type="secondary" style={{ marginTop: 8, fontSize: 12 }}>
        Источник: годовые статистические сборники 2-С МЗ УР, 2015–2024. Пустые ячейки — показатель
        не рассчитывался или нет данных.
      </Typography.Paragraph>
    </div>
  )
}
