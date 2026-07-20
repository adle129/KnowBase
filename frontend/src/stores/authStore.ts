/**
 * 认证状态管理 — Zustand Store。
 *
 * 管理:
 *   - user: 当前登录用户信息 (null=未登录)
 *   - loading: 初始化加载状态
 *
 * 操作:
 *   - login(username, password): 登录并获取用户信息
 *   - fetchUser(): 从 Token 恢复用户信息（页面刷新后）
 *   - logout(): 清空登录态并跳转
 */

import { create } from 'zustand'
import { authApi } from '../api/client'

/** 用户信息结构 */
interface User {
  id: string; username: string; email?: string
  display_name?: string; role: string
}

/** AuthStore 状态+操作 */
interface AuthState {
  user: User | null
  loading: boolean
  login: (username: string, password: string) => Promise<boolean>
  fetchUser: () => Promise<void>
  logout: () => void
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  loading: true,

  /**
   * 登录流程:
   *   1. POST /auth/login 获取双 Token
   *   2. 存入 localStorage (access_token + refresh_token)
   *   3. GET /auth/me 获取用户详情
   *   4. 更新 store 状态
   *
   * @returns 成功 true, 失败 false
   */
  login: async (username, password) => {
    try {
      const r = await authApi.login(username, password)
      localStorage.setItem('access_token', r.data.data.access_token)
      localStorage.setItem('refresh_token', r.data.data.refresh_token)
      await useAuthStore.getState().fetchUser()
      return true
    } catch { return false }
  },

  /**
   * 从 localStorage 中的 Token 恢复登录状态（页面刷新后调用）。
   * 如果 Token 已过期或用户已被删除，将 user 设为 null。
   */
  fetchUser: async () => {
    try {
      const r = await authApi.me()
      set({ user: r.data.data, loading: false })
    } catch { set({ user: null, loading: false }) }
  },

  /** 登出: 清除 localStorage → 清空 user → 跳转登录页 */
  logout: () => {
    localStorage.clear()
    set({ user: null })
    window.location.href = '/login'
  },
}))
