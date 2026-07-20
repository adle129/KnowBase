import { useEffect, useState } from 'react'
import { Table, Button, Upload, message, Tag, Space, Select } from 'antd'
import { UploadOutlined } from '@ant-design/icons'
import client from '../../api/client'

export default function DocumentManagement() {
  const [docs, setDocs] = useState([]); const [loading, setLoading] = useState(false)
  const [kbs, setKbs] = useState([]); const [selectedKb, setSelectedKb] = useState<string>('')

  const fetchKbs = async () => {
    const r = await client.get('/knowledge-bases', { params: { page_size: 50 } })
    setKbs(r.data.data.items)
  }
  const fetchDocs = async () => {
    if (!selectedKb) return; setLoading(true)
    const r = await client.get(`/knowledge-bases/${selectedKb}/documents`, { params: { page_size: 50 } })
    setDocs(r.data.data.items); setLoading(false)
  }
  useEffect(() => { fetchKbs() }, [])
  useEffect(() => { fetchDocs() }, [selectedKb])

  const columns = [
    { title:'文件名', dataIndex:'filename' },
    { title:'类型', dataIndex:'file_type' },
    { title:'状态', dataIndex:'status', render: (v:string) => <Tag color={v==='ready'?'green':v==='failed'?'red':'blue'}>{v}</Tag> },
    { title:'分块数', dataIndex:'chunk_count' },
    { title:'操作', render: (_:any, r:any) => (
      <Space>
        {r.status === 'failed' && <Button size="small" onClick={async () => { await client.post(`/documents/${r.id}/reprocess`); message.success('已重新处理'); fetchDocs() }}>重新处理</Button>}
        <Button size="small" danger onClick={async () => { await client.delete(`/documents/${r.id}`); message.success('已删除'); fetchDocs() }}>删除</Button>
      </Space>
    )},
  ]

  return (
    <div>
      <Space style={{ marginBottom:16 }}>
        <Select placeholder="选择知识库" style={{ width:200 }} options={kbs.map((k:any) => ({label:k.name, value:k.id}))} value={selectedKb} onChange={setSelectedKb} />
        {selectedKb && (
          <Upload customRequest={async (opt:any) => {
            const form = new FormData(); form.append('file', opt.file)
            await client.post(`/knowledge-bases/${selectedKb}/documents/upload`, form, { headers:{'Content-Type':'multipart/form-data'} })
            message.success('上传成功'); fetchDocs(); opt.onSuccess?.()
          }} showUploadList={false}>
            <Button icon={<UploadOutlined />}>上传文档</Button>
          </Upload>
        )}
      </Space>
      <Table columns={columns} dataSource={docs} rowKey="id" loading={loading} />
    </div>
  )
}
