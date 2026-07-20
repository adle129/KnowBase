/**
 * 对话状态管理 — Zustand Store。
 *
 * 管理对话列表、当前对话、消息列表和 SSE 流式状态。
 *
 * 核心流程:
 *   sendMessage(content) → 添加用户消息 → 发起 SSE → 逐字追加 streamingText
 *   → 流结束 → 将 streamingText 转为 AI 消息
 */

import { create } from 'zustand'
import { convApi, streamMessage } from '../api/client'

/** 单条消息 */
interface Message { id: string; role: string; content: string; sources?: object[] }

/** ChatStore 状态+操作 */
interface ChatState {
  convs: any[]                           // 对话列表
  currentConv: any | null                // 当前选中对话
  messages: Message[]                    // 当前对话的消息列表
  streaming: boolean                     // 是否正在接收 SSE 流
  streamingText: string                  // SSE 累积的文本

  loadConvs: () => Promise<void>
  createConv: (title: string, modelId?: string, kbIds?: string[]) => Promise<any>
  selectConv: (conv: any) => Promise<void>
  deleteConv: (id: string) => Promise<void>
  sendMessage: (content: string) => void
  appendStream: (text: string) => void
  finishStream: (text?: string) => void
}

export const useChatStore = create<ChatState>((set, get) => ({
  convs: [], currentConv: null, messages: [], streaming: false, streamingText: '',

  /** 加载对话列表 */
  loadConvs: async () => {
    const r = await convApi.list()
    set({ convs: r.data.data.items })
  },

  /** 创建新对话: 可选指定模型和知识库 */
  createConv: async (title, modelId, kbIds) => {
    const r = await convApi.create({ title, model_id: modelId, kb_ids: kbIds })
    set((s) => ({ convs: [r.data.data, ...s.convs], currentConv: r.data.data, messages: [] }))
    return r.data.data
  },

  /** 选中对话: 加载消息历史 */
  selectConv: async (conv) => {
    set({ currentConv: conv, streamingText: '' })
    const r = await convApi.messages(conv.id)
    set({ messages: r.data.data || [] })
  },

  /** 删除对话: 从列表中移除，如果正在查看则清空 */
  deleteConv: async (id) => {
    await convApi.delete(id)
    set((s) => ({ convs: s.convs.filter((c: any) => c.id !== id), currentConv: s.currentConv?.id === id ? null : s.currentConv }))
  },

  /**
   * 发送消息核心流程:
   *   1. 添加用户消息到 messages
   *   2. 开启 streaming，清空 streamingText
   *   3. 通过 SSE 发送，每收到 chunk → appendStream
   *   4. 流结束 → 将 streamingText 转为 AI 消息
   */
  sendMessage: (content) => {
    const userMsg: Message = { id: 'temp-' + Date.now(), role: 'user', content }
    set((s) => ({ messages: [...s.messages, userMsg], streaming: true, streamingText: '' }))
    const token = localStorage.getItem('access_token') || ''
    const conv = get().currentConv
    if (!conv) return
    streamMessage(conv.id, content, token,
      (chunk) => set((s) => ({ streamingText: s.streamingText + chunk })),
      () => {
        const text = get().streamingText
        if (text) {
          const aiMsg: Message = { id: 'ai-' + Date.now(), role: 'assistant', content: text }
          set((s) => ({ messages: [...s.messages, aiMsg], streaming: false, streamingText: '' }))
        } else { set({ streaming: false }) }
      }
    )
  },

  /** 追加 SSE 流式文本 */
  appendStream: (text) => set((s) => ({ streamingText: s.streamingText + text })),

  /** 流结束: 重置 streaming 状态 */
  finishStream: (text) => set({ streaming: false, streamingText: '' }),
}))
