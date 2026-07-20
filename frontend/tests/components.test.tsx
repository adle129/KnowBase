import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'

vi.mock('../src/api/client', () => ({
  default: { get: vi.fn(), post: vi.fn(), put: vi.fn(), delete: vi.fn() },
  authApi: { login: vi.fn(), me: vi.fn(), logout: vi.fn() },
  convApi: { list: vi.fn(), create: vi.fn(), get: vi.fn(), update: vi.fn(), delete: vi.fn(), messages: vi.fn() },
}))

const mockAuth = { user: null, loading: false, login: vi.fn(), fetchUser: vi.fn(), logout: vi.fn() }
vi.mock('../src/stores/authStore', () => ({ useAuthStore: (sel?: any) => sel ? sel(mockAuth) : mockAuth }))

const mockChat = { convs: [], currentConv: null, messages: [], streaming: false, streamingText: '',
  loadConvs: vi.fn(), createConv: vi.fn(), selectConv: vi.fn(), deleteConv: vi.fn(), sendMessage: vi.fn(),
  appendStream: vi.fn(), finishStream: vi.fn() }
vi.mock('../src/stores/chatStore', () => ({ useChatStore: () => mockChat }))

import LoginPage from '../src/pages/auth/LoginPage'
import ChatPage from '../src/pages/chat/ChatPage'

function wrap(r: any) { return <BrowserRouter>{r}</BrowserRouter> }

describe('LoginPage', () => {
  it('should render login form elements', () => {
    render(wrap(<LoginPage />))
    expect(screen.getByPlaceholderText('用户名')).toBeTruthy()
    expect(screen.getByPlaceholderText('密码')).toBeTruthy()
    // Ant Design renders button text with spaces: "登 录"
    const btn = screen.getByRole('button', { name: /登.*录/ })
    expect(btn).toBeTruthy()
  })

  it('should show validation errors on empty submit', async () => {
    render(wrap(<LoginPage />))
    const btn = screen.getByRole('button', { name: /登.*录/ })
    fireEvent.click(btn)
    await waitFor(() => { expect(screen.getByText('请输入用户名')).toBeTruthy() })
    expect(screen.getByText('请输入密码')).toBeTruthy()
  })

  it('should call login with credentials', async () => {
    mockAuth.login.mockResolvedValueOnce(true)
    render(wrap(<LoginPage />))
    fireEvent.change(screen.getByPlaceholderText('用户名'), { target: { value: 'admin' } })
    fireEvent.change(screen.getByPlaceholderText('密码'), { target: { value: 'pass' } })
    const btn = screen.getByRole('button', { name: /登.*录/ })
    fireEvent.click(btn)
    await waitFor(() => { expect(mockAuth.login).toHaveBeenCalledWith('admin', 'pass') })
  })

  it('should call login and fail gracefully', async () => {
    mockAuth.login.mockResolvedValueOnce(false)
    render(wrap(<LoginPage />))
    fireEvent.change(screen.getByPlaceholderText('用户名'), { target: { value: 'admin' } })
    fireEvent.change(screen.getByPlaceholderText('密码'), { target: { value: 'wrong' } })
    const btn = screen.getByRole('button', { name: /登.*录/ })
    fireEvent.click(btn)
    await waitFor(() => { expect(mockAuth.login).toHaveBeenCalled() })
  })
})

describe('ChatPage', () => {
  beforeEach(() => {
    mockChat.convs = []; mockChat.currentConv = null; mockChat.messages = []
    mockChat.streaming = false
  })

  it('should render sidebar and input area', () => {
    render(wrap(<ChatPage />))
    expect(screen.getByText('新建对话')).toBeTruthy()
    expect(screen.getByPlaceholderText('输入问题...')).toBeTruthy()
  })

  it('should show conversations in sidebar', () => {
    mockChat.convs = [{ id:'c1', title:'对话1' }, { id:'c2', title:'对话2' }]
    render(wrap(<ChatPage />))
    expect(screen.getByText('对话1')).toBeTruthy()
    expect(screen.getByText('对话2')).toBeTruthy()
  })

  it('should display user message bubbles', () => {
    mockChat.messages = [{ id:'m1', role:'user', content:'Hello bot' }]
    render(wrap(<ChatPage />))
    expect(screen.getByText('Hello bot')).toBeTruthy()
  })

  it('should display AI response bubbles', () => {
    mockChat.messages = [{ id:'m2', role:'assistant', content:'Hi human!' }]
    render(wrap(<ChatPage />))
    expect(screen.getByText('Hi human!')).toBeTruthy()
  })

  it('should show streaming thinking indicator', () => {
    mockChat.streaming = true; mockChat.streamingText = ''
    render(wrap(<ChatPage />))
    expect(screen.getByText('思考中...')).toBeTruthy()
  })

  it('should show partial streaming text', () => {
    mockChat.streaming = true; mockChat.streamingText = '正在生成回复内容...'
    render(wrap(<ChatPage />))
    expect(screen.getByText('正在生成回复内容...')).toBeTruthy()
  })
})
