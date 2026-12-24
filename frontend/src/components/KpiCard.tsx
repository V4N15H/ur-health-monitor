import { Card, Statistic, Tag, Tooltip, Typography } from 'antd'
import { ArrowDownOutlined, ArrowUpOutlined, MinusOutlined } from '@ant-design/icons'
import type { Kpi } from '../api/client'

const STATUS_COLOR: Record<string, string> = {
  better: '#3f8600',
  worse: '#cf1322',
  same: '#8c8c8c',
  ok: '#8c8c8c',
  no_data: '#bfbfbf',
}

const THRESHOLD_COLOR: Record<string, string> = {
  green: '#52c41a',
  yellow: '#faad14',
  red: '#f5222d',
}

const THRESHOLD_TITLE: Record<string, string> = {
  green: 'Лучше среднего по республике',
  yellow: 'В пределах среднего ±1σ',
  red: 'Хуже среднего более чем на 1σ',
}

export default function KpiCard({ kpi }: { kpi: Kpi }) {
  const noData = kpi.value === null
  const deltaColor = STATUS_COLOR[kpi.status]
  const delta = kpi.delta ?? 0
  const DeltaIcon = delta > 0 ? ArrowUpOutlined : delta < 0 ? ArrowDownOutlined : MinusOutlined

  return (
    <Card size="small" style={{ height: '100%' }}>
      <Tooltip title={`${kpi.name}. Единица: ${kpi.unit}. Направление: ${
        kpi.better_direction === 'up' ? 'больше — лучше' : kpi.better_direction === 'down' ? 'меньше — лучше' : 'нейтрально'
      }`}>
        <Typography.Text type="secondary" style={{ fontSize: 12 }}>
          {kpi.threshold_status && (
            <span
              title={THRESHOLD_TITLE[kpi.threshold_status]}
              style={{
                display: 'inline-block',
                width: 9,
                height: 9,
                borderRadius: '50%',
                background: THRESHOLD_COLOR[kpi.threshold_status],
                marginRight: 6,
              }}
            />
          )}
          {kpi.name}
        </Typography.Text>
      </Tooltip>
      <Statistic
        value={noData ? 'нет данных' : (kpi.value as number)}
        precision={noData ? 0 : 1}
        valueStyle={{ fontSize: 22, color: noData ? '#bfbfbf' : undefined }}
        suffix={noData ? null : <span style={{ fontSize: 12 }}>{kpi.unit}</span>}
      />
      <div style={{ fontSize: 12, minHeight: 20 }}>
        {kpi.delta !== undefined && kpi.delta !== null && !noData ? (
          <span style={{ color: deltaColor }}>
            {kpi.status !== 'same' && <DeltaIcon />} {kpi.delta > 0 ? '+' : ''}
            {kpi.delta} ({kpi.delta_pct != null ? `${kpi.delta_pct > 0 ? '+' : ''}${kpi.delta_pct}%` : '—'}) к {kpi.year - 1}
          </span>
        ) : (
          <span style={{ color: '#bfbfbf' }}>нет базы сравнения</span>
        )}
      </div>
      <div style={{ fontSize: 11, color: '#8c8c8c' }}>
        {kpi.rf_value !== null && <Tag style={{ fontSize: 11 }}>РФ {kpi.rf_value}</Tag>}
        {kpi.pfo_value !== null && <Tag style={{ fontSize: 11 }}>ПФО {kpi.pfo_value}</Tag>}
      </div>
    </Card>
  )
}
