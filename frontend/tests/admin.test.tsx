import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'

// All mock functions defined inside factory for vi.mock hoisting safety
vi.mock('../src/api/client', () => ({
  default: {
    get: vi.fn(), post: vi.fn(), put: vi.fn(), delete: vi.fn(),
    interceptors: { request: { use: vi.fn() }, response: { use: vi.fn() } },
  },
  authApi: { login: vi.fn(), me: vi.fn(), logout: vi.fn() },
  convApi: { list: vi.fn(), create: vi.fn(), get: vi.fn(), update: vi.fn(), delete: vi.fn(), messages: vi.fn() },
}))

vi.mock('../src/stores/authStore', () => ({
  useAuthStore: (sel?: any) => {
    const state = { user: { username: 'admin', role: 'super_admin' }, loading: false }
    return sel ? sel(state) : state
  },
}))

import client from '../src/api/client'
import Dashboard from '../src/pages/admin/Dashboard'
import UserManagement from '../src/pages/admin/UserManagement'
import ModelManagement from '../src/pages/admin/ModelManagement'
import KnowledgeBaseManagement from '../src/pages/admin/KnowledgeBaseManagement'
import AuditLogs from '../src/pages/admin/AuditLogs'

function wrap(r: any) { return <BrowserRouter>{r}</BrowserRouter> }

describe('Dashboard', () => {
  it('should render stat cards', async () => {
    (client.get as any).mockResolvedValueOnce({
      data: { data: { total_users: 10, total_kbs: 5, total_documents: 100, today_questions: 3 } }
    })
    render(wrap(<Dashboard />))
    await waitFor(() => { expect(screen.getByText('10')).toBeTruthy() })
    expect(screen.getByText('用户总数')).toBeTruthy()
    expect(screen.getByText('知识库总数')).toBeTruthy()
  })
})

describe('UserManagement', () => {
  it('should render table with columns', async () => {
    (client.get as any).mockResolvedValueOnce({ data: { data: { items: [], total: 0 } } })
    render(wrap(<UserManagement />))
    await waitFor(() => { expect(screen.getByText('创建用户')).toBeTruthy() })
    expect(screen.getByText('用户名')).toBeTruthy()
  })
})

describe('ModelManagement', () => {
  it('should render model table', async () => {
    (client.get as any).mockResolvedValueOnce({ data: { data: { items: [], total: 0 } } })
    render(wrap(<ModelManagement />))
    await waitFor(() => { expect(screen.getByText('添加模型')).toBeTruthy() })
    expect(screen.getByText('类别')).toBeTruthy()
  })
})

describe('KnowledgeBaseManagement', () => {
  it('should render KB table', async () => {
    (client.get as any).mockResolvedValueOnce({ data: { data: { items: [], total: 0 } } })
    render(wrap(<KnowledgeBaseManagement />))
    await waitFor(() => { expect(screen.getByText('创建知识库')).toBeTruthy() })
  })
})

describe('AuditLogs', () => {
  it('should render audit log table with search', async () => {
    (client.get as any).mockResolvedValueOnce({ data: { data: { items: [], total: 0 } } })
    render(wrap(<AuditLogs />))
    await waitFor(() => { expect(screen.getByPlaceholderText('按操作类型筛选')).toBeTruthy() })
  })
})
