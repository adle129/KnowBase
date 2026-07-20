/**
 * 登录页面。
 *
 * 居中卡片布局，包含用户名和密码输入框。
 * 表单校验: 用户名为空提示、密码为空提示。
 * 登录成功 → 跳转 /chat，失败 → 显示错误提示。
 */

import { useState } from 'react'
import { Form, Input, Button, Card, message } from 'antd'
import { UserOutlined, LockOutlined } from '@ant-design/icons'
import { useAuthStore } from '../../stores/authStore'

export default function LoginPage() {
  const [loading, setLoading] = useState(false)
  const login = useAuthStore((s) => s.login)

  /** 表单提交: 调用 authStore.login，根据结果提示 */
  const onFinish = async (v: any) => {
    setLoading(true)
    const ok = await login(v.username, v.password)
    setLoading(false)
    if (ok) { message.success('登录成功'); window.location.href = '/chat' }
    else message.error('用户名或密码错误')
  }

  return (
    <div style={{ display:'flex', justifyContent:'center', alignItems:'center', height:'100vh', background:'#f0f2f5' }}>
      <Card title="KnowBase 企业知识库" style={{ width:400 }}>
        <Form onFinish={onFinish} size="large">
          {/* 用户名输入框 */}
          <Form.Item name="username" rules={[{ required:true, message:'请输入用户名' }]}>
            <Input prefix={<UserOutlined />} placeholder="用户名" />
          </Form.Item>
          {/* 密码输入框 */}
          <Form.Item name="password" rules={[{ required:true, message:'请输入密码' }]}>
            <Input.Password prefix={<LockOutlined />} placeholder="密码" />
          </Form.Item>
          {/* 登录按钮: loading 状态防止重复提交 */}
          <Form.Item>
            <Button type="primary" htmlType="submit" loading={loading} block>登录</Button>
          </Form.Item>
        </Form>
      </Card>
    </div>
  )
}
