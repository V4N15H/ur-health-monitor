import { Layout, Menu, Select, Space, Typography } from 'antd'
import { Link, Route, Routes, useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import { usePeriods, useTerritories } from './api/client'
import AnalyticsPage from './pages/AnalyticsPage'
import AdminPage from './pages/AdminPage'
import DashboardPage from './pages/DashboardPage'
import DynamicsPage from './pages/DynamicsPage'
import IndicatorsPage from './pages/IndicatorsPage'
import ProfilePage from './pages/ProfilePage'
import TerritoriesPage from './pages/TerritoriesPage'

const { Header, Content } = Layout

const MENU = [
  { key: '/', label: <Link to="/">Дашборд</Link> },
  { key: '/dynamics', label: <Link to="/dynamics">Динамика</Link> },
  { key: '/territories', label: <Link to="/territories">Территории</Link> },
  { key: '/analytics', label: <Link to="/analytics">Аналитика</Link> },
  { key: '/indicators', label: <Link to="/indicators">Справочник</Link> },
  { key: '/admin', label: <Link to="/admin">Импорт</Link> },
]

export default function App() {
  const location = useLocation()
  const navigate = useNavigate()
  const [params, setParams] = useSearchParams()
  const { data: periods } = usePeriods()
  const { data: territories } = useTerritories()

  const year = Number(params.get('year') ?? 2024)
  const territory = params.get('territory') ?? 'UDM'

  const update = (key: string, value: string | number) => {
    const next = new URLSearchParams(params)
    next.set(key, String(value))
    setParams(next, { replace: true })
  }

  const selectedKey = MENU.find((m) =>
    m.key === '/' ? location.pathname === '/' : location.pathname.startsWith(m.key),
  )?.key

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Header style={{ display: 'flex', alignItems: 'center', gap: 24 }}>
        <Typography.Text strong style={{ color: '#fff', whiteSpace: 'nowrap' }}>
          Мониторинг здоровья УР
        </Typography.Text>
        <Menu
          theme="dark"
          mode="horizontal"
          selectedKeys={selectedKey ? [selectedKey] : []}
          items={MENU}
          style={{ flex: 1, minWidth: 0 }}
        />
        <Space>
          <Select
            value={territory}
            onChange={(v) => {
              update('territory', v)
              if (location.pathname.startsWith('/territories/')) {
                navigate(`/territories/${v}?${params.toString()}`)
              }
            }}
            options={(territories?.items ?? [])
              .filter((t) => !t.is_aggregate || t.code === 'UDM')
              .map((t) => ({ value: t.code, label: t.name }))}
            showSearch
            optionFilterProp="label"
            style={{ width: 200 }}
          />
          <Select
            value={year}
            onChange={(v) => update('year', v)}
            options={(periods?.years ?? []).map((y) => ({ value: y, label: String(y) }))}
            style={{ width: 90 }}
          />
        </Space>
      </Header>
      <Content style={{ padding: 24 }}>
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/dynamics" element={<DynamicsPage />} />
          <Route path="/territories" element={<TerritoriesPage />} />
          <Route path="/territories/:code" element={<ProfilePage />} />
          <Route path="/analytics" element={<AnalyticsPage />} />
          <Route path="/indicators" element={<IndicatorsPage />} />
          <Route path="/admin" element={<AdminPage />} />
        </Routes>
      </Content>
    </Layout>
  )
}
