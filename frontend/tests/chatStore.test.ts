import { describe, it, expect, vi, beforeEach } from 'vitest'

vi.mock('axios', () => ({ default: { create: () => ({ get: vi.fn(), post: vi.fn(), interceptors: { request:{use:vi.fn()}, response:{use:vi.fn()} } }) } }))

import { useChatStore } from '../src/stores/chatStore'

describe('ChatStore', () => {
  beforeEach(() => {
    useChatStore.setState({ convs:[], currentConv:null, messages:[], streaming:false, streamingText:'' })
  })

  it('should start with empty state', () => {
    const s = useChatStore.getState()
    expect(s.convs).toEqual([])
    expect(s.currentConv).toBeNull()
    expect(s.messages).toEqual([])
    expect(s.streaming).toBe(false)
  })

  it('should append stream text', () => {
    useChatStore.getState().appendStream('Hello')
    expect(useChatStore.getState().streamingText).toBe('Hello')
    useChatStore.getState().appendStream(' World')
    expect(useChatStore.getState().streamingText).toBe('Hello World')
  })

  it('should finish streaming', () => {
    useChatStore.setState({ streaming: true, streamingText: 'Done' })
    useChatStore.getState().finishStream()
    expect(useChatStore.getState().streaming).toBe(false)
    expect(useChatStore.getState().streamingText).toBe('')
  })

  it('should add user message and start streaming on send', () => {
    // Mock fetch
    global.fetch = vi.fn().mockResolvedValue({ body: null })
    useChatStore.setState({ currentConv: { id:'c1' }, streaming: false })
    localStorage.setItem('access_token', 'tok')
    useChatStore.getState().sendMessage('Hello bot')
    const s = useChatStore.getState()
    expect(s.messages.length).toBeGreaterThanOrEqual(1)
    if (s.messages.length > 0) expect(s.messages[0].role).toBe('user')
    expect(s.streaming).toBe(true)
  })
})
