/**
 * 应用根组件 — 路由配置 & 认证守卫。
 *
 * 路由结构:
 *   /login    - 登录页（公开）
 *   /chat     - 对话页（需登录）
 *   /admin/*  - 管理后台（需管理员角色）
 *     /admin              - 数据概览
 *     /admin/users        - 用户管理
 *     /admin/knowledge-bases - 知识库管理
 *     /admin/documents    - 文档管理
 *     /admin/models       - 模型管理
 *     /admin/audits       - 审计日志
 *
 * Protected 组件:
 *   - 加载中 → Spin 转圈
 *   - 未登录 → 重定向 /login
 *   - admin=true & 非管理员 → 重定向 /chat
 */

import { useEffect } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { Spin } from 'antd'
import { useAuthStore } from './stores/authStore'
import LoginPage from './pages/auth/LoginPage'
import ChatPage from './pages/chat/ChatPage'
import AdminLayout from './components/layout/AdminLayout'
import Dashboard from './pages/admin/Dashboard'
import UserManagement from './pages/admin/UserManagement'
import KnowledgeBaseManagement from './pages/admin/KnowledgeBaseManagement'
import DocumentManagement from './pages/admin/DocumentManagement'
import ModelManagement from './pages/admin/ModelManagement'
import AuditLogs from './pages/admin/AuditLogs'

/**
 * 路由守卫组件。
 *
 * @param children 被保护的子组件
 * @param admin 是否需要管理员权限（默认 false）
 */
function Protected({ children, admin }: { children: any; admin?: boolean }) {
  const { user, loading } = useAuthStore()
  if (loading) return <Spin style={{ display:'block', margin:'200px auto' }} />
  if (!user) return <Navigate to="/login" />
  if (admin && user.role !== 'super_admin' && user.role !== 'kb_admin') return <Navigate to="/chat" />
  return children
}

export default function App() {
  const { fetchUser, loading } = useAuthStore()
  // 启动时尝试从 localStorage 恢复登录状态
  useEffect(() => { fetchUser() }, [])

  if (loading) return <Spin style={{ display:'block', margin:'200px auto' }} size="large" />

  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/chat" element={<Protected><ChatPage /></Protected>} />
      <Route path="/admin" element={<Protected admin><AdminLayout /></Protected>}>
        <Route index element={<Dashboard />} />
        <Route path="users" element={<UserManagement />} />
        <Route path="knowledge-bases" element={<KnowledgeBaseManagement />} />
        <Route path="documents" element={<DocumentManagement />} />
        <Route path="models" element={<ModelManagement />} />
        <Route path="audits" element={<AuditLogs />} />
      </Route>
      <Route path="*" element={<Navigate to="/chat" />} />
    </Routes>
  )
}
