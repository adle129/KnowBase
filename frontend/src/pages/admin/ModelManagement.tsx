import { useEffect, useState } from 'react'
import { Table, Button, Modal, Form, Input, Select, message, Tag, Space } from 'antd'
import { PlusOutlined } from '@ant-design/icons'
import client from '../../api/client'

export default function ModelManagement() {
  const [models, setModels] = useState([]); const [loading, setLoading] = useState(false)
  const [open, setOpen] = useState(false); const [form] = Form.useForm()

  const fetch = async () => {
    setLoading(true)
    const r = await client.get('/models', { params: { page_size: 50 } })
    setModels(r.data.data.items); setLoading(false)
  }
  useEffect(() => { fetch() }, [])

  const handleCreate = async () => {
    const v = await form.validateFields()
    await client.post('/models', v)
    message.success('添加成功'); setOpen(false); form.resetFields(); fetch()
  }

  const columns = [
    { title:'名称', dataIndex:'name' },
    { title:'类别', dataIndex:'category' },
    { title:'Provider', dataIndex:'provider' },
    { title:'模型', dataIndex:'model_name' },
    { title:'默认', dataIndex:'is_default', render: (v:boolean) => v ? <Tag color="blue">默认</Tag> : null },
    { title:'状态', dataIndex:'health_status', render: (v:string) => <Tag color={v==='healthy'?'green':'red'}>{v}</Tag> },
    { title:'操作', render: (_:any, r:any) => (
      <Space>
        <Button size="small" onClick={async () => { await client.post(`/models/${r.id}/set-default`); message.success('已设为默认'); fetch() }}>设默认</Button>
        <Button size="small" danger onClick={async () => { await client.delete(`/models/${r.id}`); message.success('已删除'); fetch() }}>删除</Button>
      </Space>
    )},
  ]

  return (
    <div>
      <Button type="primary" icon={<PlusOutlined />} onClick={() => setOpen(true)} style={{ marginBottom:16 }}>添加模型</Button>
      <Table columns={columns} dataSource={models} rowKey="id" loading={loading} />
      <Modal open={open} title="添加模型" onCancel={() => setOpen(false)} onOk={handleCreate}>
        <Form form={form} layout="vertical">
          <Form.Item name="name" label="名称" rules={[{ required:true }]}><Input /></Form.Item>
          <Form.Item name="category" label="类别" rules={[{ required:true }]}><Select options={[{label:'LLM',value:'llm'},{label:'Embedding',value:'embedding'},{label:'Reranker',value:'reranker'},{label:'Multimodal',value:'multimodal'}]} /></Form.Item>
          <Form.Item name="provider" label="Provider" rules={[{ required:true }]}><Select options={[{label:'OpenAI',value:'openai'},{label:'Ollama',value:'ollama'},{label:'vLLM',value:'vllm'}]} /></Form.Item>
          <Form.Item name="api_base_url" label="API URL"><Input placeholder="https://api.openai.com/v1" /></Form.Item>
          <Form.Item name="api_key" label="API Key"><Input.Password /></Form.Item>
          <Form.Item name="model_name" label="模型名" rules={[{ required:true }]}><Input placeholder="gpt-4o" /></Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
