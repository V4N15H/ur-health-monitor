import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Alert, Button, Card, Form, Input, InputNumber, Table, Tag, Typography, Upload } from 'antd'
import { InboxOutlined } from '@ant-design/icons'

interface Batch {
  id: number
  year: number
  file_name: string
  status: string
  tables_parsed: number
  facts_loaded: number
  finished_at: string | null
  log: string | null
}

export default function AdminPage() {
  const queryClient = useQueryClient()
  const [token, setToken] = useState(localStorage.getItem('urhm-admin-token') ?? '')
  const [year, setYear] = useState<number>(2025)
  const [file, setFile] = useState<File | null>(null)
  const [result, setResult] = useState<{ ok: boolean; text: string } | null>(null)
  const [loading, setLoading] = useState(false)

  const batches = useQuery({
    queryKey: ['import-batches'],
    queryFn: async () => {
      const r = await fetch('/api/import')
      if (!r.ok) throw new Error(await r.text())
      return r.json() as Promise<{ items: Batch[] }>
    },
  })

  const submit = async () => {
    if (!file) return
    setLoading(true)
    setResult(null)
    localStorage.setItem('urhm-admin-token', token)
    const body = new FormData()
    body.append('file', file)
    try {
      const r = await fetch(`/api/import?year=${year}`, {
        method: 'POST',
        headers: { 'X-Admin-Token': token },
        body,
      })
      const text = await r.text()
      if (r.ok) {
        const d = JSON.parse(text)
        setResult({
          ok: true,
          text: `Выпуск ${d.year} загружен: таблиц ${d.tables_parsed}, фактов ${d.facts_loaded}; ` +
            `валидация: ${d.validation.checked} групп, расхождений ${d.validation.issues} (${d.validation.errors} error).`,
        })
        queryClient.invalidateQueries({ queryKey: ['import-batches'] })
      } else {
        setResult({ ok: false, text: `${r.status}: ${text}` })
      }
    } catch (e) {
      setResult({ ok: false, text: String(e) })
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ maxWidth: 900 }}>
      <Typography.Title level={4}>Импорт выпуска сборника 2-С</Typography.Title>
      <Card size="small" style={{ marginBottom: 16 }}>
        <Form layout="inline" style={{ gap: 12 }}>
          <Form.Item label="Год выпуска">
            <InputNumber value={year} onChange={(v) => setYear(v ?? 2025)} min={2015} max={2100} />
          </Form.Item>
          <Form.Item label="Файл DOCX">
            <Upload
              accept=".docx"
              maxCount={1}
              beforeUpload={(f) => {
                setFile(f)
                return false
              }}
              onRemove={() => setFile(null)}
            >
              <Button icon={<InboxOutlined />}>Выбрать файл</Button>
            </Upload>
          </Form.Item>
          <Form.Item label="Токен администратора">
            <Input.Password
              value={token}
              onChange={(e) => setToken(e.target.value)}
              style={{ width: 180 }}
              placeholder="X-Admin-Token"
            />
          </Form.Item>
          <Form.Item>
            <Button type="primary" onClick={submit} loading={loading} disabled={!file}>
              Импортировать
            </Button>
          </Form.Item>
        </Form>
        <Typography.Paragraph type="secondary" style={{ fontSize: 12, marginTop: 8 }}>
          Принимается DOCX (конвертация DOC → DOCX — офлайн через LibreOffice). Новая редакция
          получает наивысший приоритет версионности; после загрузки автоматически запускается
          валидация сумм.
        </Typography.Paragraph>
        {result && (
          <Alert style={{ marginTop: 8 }} type={result.ok ? 'success' : 'error'} message={result.text} showIcon />
        )}
      </Card>

      <Card size="small" title="Журнал импорта">
        <Table
          size="small"
          rowKey="id"
          loading={batches.isLoading}
          dataSource={batches.data?.items ?? []}
          pagination={{ pageSize: 10 }}
          columns={[
            { title: 'ID', dataIndex: 'id', width: 56 },
            { title: 'Год', dataIndex: 'year', width: 70 },
            { title: 'Файл', dataIndex: 'file_name' },
            {
              title: 'Статус',
              dataIndex: 'status',
              width: 90,
              render: (s: string) => <Tag color={s === 'ok' ? 'green' : 'red'}>{s}</Tag>,
            },
            { title: 'Таблиц', dataIndex: 'tables_parsed', width: 80, align: 'right' },
            { title: 'Фактов', dataIndex: 'facts_loaded', width: 90, align: 'right' },
          ]}
        />
      </Card>
    </div>
  )
}
