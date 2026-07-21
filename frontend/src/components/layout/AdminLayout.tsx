import { Layout, Menu, Button } from 'antd'
import { DashboardOutlined, UserOutlined, BookOutlined, FileOutlined, RobotOutlined, AuditOutlined, MessageOutlined } from '@ant-design/icons'
import { Outlet, useNavigate, useLocation } from 'react-router-dom'
import { useAuthStore } from '../../stores/authStore'

const items = [
  { key: '/admin', icon: <DashboardOutlined />, label: '数据概览' },
  { key: '/admin/users', icon: <UserOutlined />, label: '用户管理' },
  { key: '/admin/knowledge-bases', icon: <BookOutlined />, label: '知识库管理' },
  { key: '/admin/documents', icon: <FileOutlined />, label: '文档管理' },
  { key: '/admin/models', icon: <RobotOutlined />, label: '模型管理' },
  { key: '/admin/audits', icon: <AuditOutlined />, label: '审计日志' },
]

export default function AdminLayout() {
  const nav = useNavigate(); const loc = useLocation(); const user = useAuthStore((s) => s.user)
  return (
    <Layout style={{ minHeight:'100vh' }}>
      <Layout.Sider>
        <div style={{ color:'#fff', padding:'16px', fontSize:16, fontWeight:'bold' }}>KnowBase 管理</div>
        <Menu theme="dark" selectedKeys={[loc.pathname]} items={items} onClick={({ key }) => nav(key)} />
      </Layout.Sider>
      <Layout>
        <Layout.Header style={{ background:'#fff', padding:'0 24px', display:'flex', justifyContent:'space-between', alignItems:'center' }}>
          <Button type="link" icon={<MessageOutlined />} onClick={() => nav('/chat')}>返回对话</Button>
          <span>{user?.username} ({user?.role})</span>
        </Layout.Header>
        <Layout.Content style={{ padding:24 }}><Outlet /></Layout.Content>
      </Layout>
    </Layout>
  )
}
