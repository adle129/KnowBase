/**
 * API 客户端 — Axios 实例封装。
 *
 * 功能:
 *   1. 自动附加 Authorization Bearer Token
 *   2. 401 时自动尝试 Refresh Token 刷新
 *   3. 刷新成功 → 重放原请求
 *   4. 刷新失败 → 清除登录态并跳转登录页
 *   5. SSE 流式消息消费（用于对话 RAG 回答）
 */

import axios from 'axios'

// ===== Axios 实例 =====

const client = axios.create({ baseURL: '/api/v1' })

/**
 * 请求拦截器: 自动从 localStorage 读取 access_token 并附加到请求头。
 * 每次请求都会带上最新的 Token，过期后由响应拦截器处理刷新。
 */
client.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

/**
 * 响应拦截器: 当收到 401 时自动使用 refresh_token 刷新。
 *
 * 流程:
 *   401 → 用 refresh_token 换新 access_token → 存入 localStorage → 重放请求
 *   如果刷新也失败 → 清空登录态 → 跳转 /login
 */
client.interceptors.response.use(
  (res) => res,
  async (error) => {
    const orig = error.config
    if (error.response?.status === 401 && !orig._retry) {
      orig._retry = true  // 防止无限循环
      const refresh = localStorage.getItem('refresh_token')
      if (refresh) {
        try {
          const { data } = await axios.post('/api/v1/auth/refresh', { refresh_token: refresh })
          localStorage.setItem('access_token', data.data.access_token)
          localStorage.setItem('refresh_token', data.data.refresh_token)
          orig.headers.Authorization = `Bearer ${data.data.access_token}`
          return client(orig)  // 重放原请求
        } catch { localStorage.clear(); window.location.href = '/login' }
      }
    }
    return Promise.reject(error)
  }
)

export default client

// ===== 认证 API =====

/** 认证相关 API 封装 */
export const authApi = {
  /** POST /auth/login — 用户名+密码登录，返回双 Token */
  login: (username: string, password: string) => client.post('/auth/login', { username, password }),
  /** GET /auth/me — 获取当前登录用户信息 */
  me: () => client.get('/auth/me'),
  /** POST /auth/logout — 登出 */
  logout: () => client.post('/auth/logout'),
}

// ===== 对话 API =====

/** 对话 CRUD API 封装 */
export const convApi = {
  /** GET /conversations — 对话列表（支持分页+关键词搜索） */
  list: (params?: object) => client.get('/conversations', { params }),
  /** POST /conversations — 创建新对话 */
  create: (data: object) => client.post('/conversations', data),
  /** GET /conversations/:id — 对话详情 */
  get: (id: string) => client.get(`/conversations/${id}`),
  /** PUT /conversations/:id — 更新对话（重命名） */
  update: (id: string, data: object) => client.put(`/conversations/${id}`, data),
  /** DELETE /conversations/:id — 删除对话 */
  delete: (id: string) => client.delete(`/conversations/${id}`),
  /** GET /conversations/:id/messages — 消息历史 */
  messages: (id: string) => client.get(`/conversations/${id}/messages`),
}

// ===== SSE 流式消息 =====

/**
 * 通过 SSE (Server-Sent Events) 发送消息并流式接收回复。
 *
 * 协议: text/event-stream
 *   每行格式: data: {"content": "chunk text", ...}
 *
 * @param convId  对话 ID
 * @param content 用户消息内容
 * @param token   JWT access_token
 * @param onChunk 每收到一段文本时回调
 * @param onDone  流结束时回调
 */
export function streamMessage(
  convId: string, content: string, token: string,
  onChunk: (s: string) => void, onDone: () => void
) {
  fetch(`/api/v1/conversations/${convId}/messages`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
    body: JSON.stringify({ content }),
  }).then(async (resp) => {
    const reader = resp.body?.getReader()
    if (!reader) return
    const decoder = new TextDecoder()
    // 逐块读取 SSE 流
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      const text = decoder.decode(value)
      for (const line of text.split('\n')) {
        if (line.startsWith('data: ')) {
          try { const d = JSON.parse(line.slice(6)); if (d.content) onChunk(d.content) } catch {}
        }
      }
    }
    onDone()
  })
}
