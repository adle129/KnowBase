import { useEffect, useState } from 'react'
import { Table, Button, Modal, Form, Input, Select, message, Popconfirm, Space } from 'antd'
import { PlusOutlined } from '@ant-design/icons'
import client from '../../api/client'

export default function UserManagement() {
  const [users, setUsers] = useState([]); const [loading, setLoading] = useState(false)
  const [open, setOpen] = useState(false); const [form] = Form.useForm()
  const [total, setTotal] = useState(0); const [page, setPage] = useState(1)

  const fetchUsers = async () => {
    setLoading(true)
    const r = await client.get('/users', { params: { page, page_size: 20 } })
    setUsers(r.data.data.items); setTotal(r.data.data.total); setLoading(false)
  }
  useEffect(() => { fetchUsers() }, [page])

  const handleCreate = async () => {
    const v = await form.validateFields()
    await client.post('/users', v)
    message.success('创建成功'); setOpen(false); form.resetFields(); fetchUsers()
  }

  const handleDelete = async (id: string) => {
    await client.delete(`/users/${id}`)
    message.success('已删除'); fetchUsers()
  }

  const columns = [
    { title:'用户名', dataIndex:'username' },
    { title:'显示名', dataIndex:'display_name' },
    { title:'角色', dataIndex:'role' },
    { title:'状态', dataIndex:'is_active', render: (v:boolean) => v ? '启用' : '禁用' },
    { title:'操作', render: (_:any, r:any) => (
      <Popconfirm title="确定删除?" onConfirm={() => handleDelete(r.id)}>
        <Button type="link" danger>删除</Button>
      </Popconfirm>
    )},
  ]

  return (
    <div>
      <Space style={{ marginBottom:16 }}><Button type="primary" icon={<PlusOutlined />} onClick={() => setOpen(true)}>创建用户</Button></Space>
      <Table columns={columns} dataSource={users} rowKey="id" loading={loading}
        pagination={{ total, current:page, pageSize:20, onChange:(p) => setPage(p) }} />
      <Modal open={open} title="创建用户" onCancel={() => setOpen(false)} onOk={handleCreate}>
        <Form form={form} layout="vertical">
          <Form.Item name="username" label="用户名" rules={[{ required:true }]}><Input /></Form.Item>
          <Form.Item name="password" label="密码" rules={[{ required:true, min:6 }]}><Input.Password /></Form.Item>
          <Form.Item name="display_name" label="显示名"><Input /></Form.Item>
          <Form.Item name="role" label="角色" initialValue="user"><Select options={[{label:'管理员',value:'super_admin'},{label:'KB管理员',value:'kb_admin'},{label:'普通用户',value:'user'}]} /></Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
