import { useQuery } from '@tanstack/react-query'
import { Col, Row, Spin, Typography } from 'antd'
import { useSearchParams } from 'react-router-dom'
import { api, useTerritories } from '../api/client'
import KpiCard from '../components/KpiCard'

const SECTION_TITLES: Record<string, string> = {
  demography: 'Демография',
  mortality: 'Смертность',
  morbidity: 'Заболеваемость',
}

export default function DashboardPage() {
  const [params] = useSearchParams()
  const year = Number(params.get('year') ?? 2024)
  const territory = params.get('territory') ?? 'UDM'
  const { data: territories } = useTerritories()

  const { data, isLoading } = useQuery({
    queryKey: ['dashboard', year, territory],
    queryFn: () => api.dashboard(year, territory),
  })

  if (isLoading) return <Spin size="large" style={{ display: 'block', margin: '80px auto' }} />

  const terrName = territories?.items.find((t) => t.code === territory)?.name ?? territory
  const sections = ['demography', 'mortality', 'morbidity']

  return (
    <div>
      <Typography.Title level={4}>
        Сводка ключевых показателей — {terrName}, {year} г.
      </Typography.Title>
      {sections.map((section) => (
        <div key={section} style={{ marginBottom: 24 }}>
          <Typography.Title level={5} type="secondary">
            {SECTION_TITLES[section]}
          </Typography.Title>
          <Row gutter={[12, 12]}>
            {data?.kpis
              .filter((k) => k.section === section)
              .map((k) => (
                <Col xs={12} sm={8} md={6} lg={6} key={k.code}>
                  <KpiCard kpi={k} />
                </Col>
              ))}
          </Row>
        </div>
      ))}
    </div>
  )
}
