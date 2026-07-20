import { describe, it, expect, vi, beforeEach } from 'vitest'

// Mock the API module BEFORE any store import
vi.mock('../src/api/client', () => {
  const mockAxios = {
    get: vi.fn(), post: vi.fn(), put: vi.fn(), delete: vi.fn(),
    interceptors: { request:{use:vi.fn()}, response:{use:vi.fn()} },
  }
  return {
    default: mockAxios,
    authApi: {
      login: vi.fn(),
      me: vi.fn(),
      logout: vi.fn(),
    },
  }
})

import { useAuthStore } from '../src/stores/authStore'
import { authApi } from '../src/api/client'

describe('AuthStore', () => {
  beforeEach(() => {
    localStorage.clear()
    useAuthStore.setState({ user: null, loading: true })
    vi.clearAllMocks()
  })

  it('should start with null user and loading=true', () => {
    const state = useAuthStore.getState()
    expect(state.user).toBeNull()
    expect(state.loading).toBe(true)
  })

  it('should login successfully and store tokens', async () => {
    vi.mocked(authApi.login).mockResolvedValueOnce({
      data: { data: { access_token: 'at-token', refresh_token: 'rt-token' } },
    } as any)
    vi.mocked(authApi.me).mockResolvedValueOnce({
      data: { data: { id: '1', username: 'admin', role: 'super_admin' } },
    } as any)

    const ok = await useAuthStore.getState().login('admin', 'pass')
    expect(ok).toBe(true)
    expect(localStorage.getItem('access_token')).toBe('at-token')
    expect(localStorage.getItem('refresh_token')).toBe('rt-token')
    const s = useAuthStore.getState()
    expect(s.user?.username).toBe('admin')
  })

  it('should return false on login failure', async () => {
    vi.mocked(authApi.login).mockRejectedValueOnce(new Error('401'))
    const ok = await useAuthStore.getState().login('admin', 'wrong')
    expect(ok).toBe(false)
  })

  it('should clear tokens and user on logout', () => {
    useAuthStore.setState({ user: { id: '1', username: 'x', role: 'user' } as any, loading: false })
    localStorage.setItem('access_token', 'at')
    try { useAuthStore.getState().logout() } catch { /* navigation redirect */ }
    expect(localStorage.getItem('access_token')).toBeNull()
  })

  it('should fetch user successfully', async () => {
    vi.mocked(authApi.me).mockResolvedValueOnce({
      data: { data: { id: '2', username: 'testuser', role: 'user' } },
    } as any)
    await useAuthStore.getState().fetchUser()
    const s = useAuthStore.getState()
    expect(s.user?.username).toBe('testuser')
    expect(s.loading).toBe(false)
  })

  it('should set user=null on fetch failure', async () => {
    vi.mocked(authApi.me).mockRejectedValueOnce(new Error('401'))
    await useAuthStore.getState().fetchUser()
    expect(useAuthStore.getState().user).toBeNull()
    expect(useAuthStore.getState().loading).toBe(false)
  })
})
