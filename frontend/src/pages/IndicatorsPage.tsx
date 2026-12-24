import { useState } from 'react'
import { Input, Segmented, Table, Tag, Tooltip } from 'antd'
import { useIndicators } from '../api/client'

const SECTIONS: Record<string, string> = {
  demography: 'Демография',
  mortality: 'Смертность',
  morbidity: 'Заболеваемость',
  population: 'Население',
}

export default function IndicatorsPage() {
  const { data } = useIndicators()
  const [section, setSection] = useState<string>('all')
  const [search, setSearch] = useState('')

  const items = (data?.items ?? []).filter(
    (i) =>
      (section === 'all' || i.section === section) &&
      (search === '' ||
        i.name.toLowerCase().includes(search.toLowerCase()) ||
        i.code.toLowerCase().includes(search.toLowerCase())),
  )

  return (
    <div>
      <Segmented
        value={section}
        onChange={(v) => setSection(v as string)}
        options={[{ value: 'all', label: 'Все' }, ...Object.entries(SECTIONS).map(([value, label]) => ({ value, label }))]}
        style={{ marginRight: 12, marginBottom: 12 }}
      />
      <Input.Search
        placeholder="Поиск по названию или коду"
        onSearch={setSearch}
        style={{ width: 320, marginBottom: 12 }}
        allowClear
      />
      <Table
        size="small"
        rowKey="code"
        dataSource={items}
        pagination={{ pageSize: 30, size: 'small' }}
        columns={[
          { title: 'Код', dataIndex: 'code', width: 220 },
          { title: 'Название', dataIndex: 'name' },
          {
            title: 'Раздел',
            dataIndex: 'section',
            width: 150,
            render: (s: string) => SECTIONS[s] ?? s,
          },
          { title: 'Единица', dataIndex: 'unit', width: 150 },
          {
            title: 'Направление',
            dataIndex: 'better_direction',
            width: 150,
            render: (d: string) =>
              d === 'up' ? (
                <Tag color="green">больше — лучше</Tag>
              ) : d === 'down' ? (
                <Tag color="red">меньше — лучше</Tag>
              ) : (
                <Tooltip title="Направление не задано">
                  <Tag>нейтрально</Tag>
                </Tooltip>
              ),
          },
        ]}
      />
    </div>
  )
}
