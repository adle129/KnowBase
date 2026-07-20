import { useEffect, useState } from 'react'
import { Table, Input, Space } from 'antd'
import client from '../../api/client'

export default function AuditLogs() {
  const [logs, setLogs] = useState([]); const [loading, setLoading] = useState(false)
  const [total, setTotal] = useState(0); const [page, setPage] = useState(1)
  const [action, setAction] = useState('')

  const fetch = async () => {
    setLoading(true); const r = await client.get('/audits', { params: { page, page_size: 20, action: action || undefined } })
    setLogs(r.data.data.items); setTotal(r.data.data.total); setLoading(false)
  }
  useEffect(() => { fetch() }, [page, action])

  const columns = [
    { title:'操作', dataIndex:'action', width:150 },
    { title:'操作人', dataIndex:'operator_id', width:150 },
    { title:'目标类型', dataIndex:'target_type', width:100 },
    { title:'时间', dataIndex:'created_at', width:180 },
  ]

  return (
    <div>
      <Space style={{ marginBottom:16 }}>
        <Input.Search placeholder="按操作类型筛选" value={action} onChange={(e) => setAction(e.target.value)} style={{ width:300 }} />
      </Space>
      <Table columns={columns} dataSource={logs} rowKey="id" loading={loading}
        pagination={{ total, current:page, pageSize:20, onChange:(p) => setPage(p) }} />
    </div>
  )
}
