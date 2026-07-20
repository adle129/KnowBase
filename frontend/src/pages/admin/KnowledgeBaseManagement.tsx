import { useEffect, useState } from 'react'
import { Table, Button, Modal, Form, Input, Select, message, Space } from 'antd'
import { PlusOutlined } from '@ant-design/icons'
import client from '../../api/client'

export default function KnowledgeBaseManagement() {
  const [kbs, setKbs] = useState([]); const [loading, setLoading] = useState(false)
  const [open, setOpen] = useState(false); const [form] = Form.useForm()

  const fetch = async () => {
    setLoading(true); const r = await client.get('/knowledge-bases', { params: { page_size: 50 } })
    setKbs(r.data.data.items); setLoading(false)
  }
  useEffect(() => { fetch() }, [])

  const handleCreate = async () => {
    const v = await form.validateFields()
    await client.post('/knowledge-bases', v)
    message.success('创建成功'); setOpen(false); form.resetFields(); fetch()
  }

  const columns = [
    { title:'名称', dataIndex:'name' },
    { title:'描述', dataIndex:'description', ellipsis:true },
    { title:'可见性', dataIndex:'visibility' },
    { title:'文档数', dataIndex:'doc_count' },
    { title:'操作', render: (_:any, r:any) => (
      <Space>
        <Button size="small" danger onClick={async () => { await client.delete(`/knowledge-bases/${r.id}`); message.success('已删除'); fetch() }}>删除</Button>
      </Space>
    )},
  ]

  return (
    <div>
      <Button type="primary" icon={<PlusOutlined />} onClick={() => setOpen(true)} style={{ marginBottom:16 }}>创建知识库</Button>
      <Table columns={columns} dataSource={kbs} rowKey="id" loading={loading} />
      <Modal open={open} title="创建知识库" onCancel={() => setOpen(false)} onOk={handleCreate}>
        <Form form={form} layout="vertical">
          <Form.Item name="name" label="名称" rules={[{ required:true }]}><Input /></Form.Item>
          <Form.Item name="description" label="描述"><Input.TextArea /></Form.Item>
          <Form.Item name="visibility" label="可见性" initialValue="private">
            <Select options={[{label:'公开',value:'public'},{label:'私有',value:'private'}]} />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
