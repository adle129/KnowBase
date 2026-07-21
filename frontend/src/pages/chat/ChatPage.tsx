/**
 * 对话页面 — 三栏布局。
 *
 * 左栏(260px): 历史对话列表 + 新建对话按钮 + 删除确认
 * 中栏(flex): 消息展示区 + 底部输入框
 * 右栏(未来): 可折叠的引用来源面板
 *
 * SSE 流式: streamingText 逐字显示，流结束自动转为 AI 消息
 */

import { useEffect, useState } from 'react'
import { Layout, Input, Button, List, Typography, Popconfirm, Modal, Space } from 'antd'
import { PlusOutlined, DeleteOutlined, SettingOutlined, LogoutOutlined } from '@ant-design/icons'
import { useChatStore } from '../../stores/chatStore'
import { useAuthStore } from '../../stores/authStore'
import { useNavigate } from 'react-router-dom'

const { Sider, Content, Header } = Layout

export default function ChatPage() {
  const { convs, currentConv, messages, streaming, streamingText,
          loadConvs, createConv, selectConv, deleteConv, sendMessage } = useChatStore()
  const user = useAuthStore((s) => s.user)
  const logout = useAuthStore((s) => s.logout)
  const nav = useNavigate()
  const isAdmin = user?.role === 'super_admin' || user?.role === 'kb_admin'
  const [input, setInput] = useState('')        // 输入框内容
  const [newConvOpen, setNewConvOpen] = useState(false)  // 新建对话 Modal
  const [newTitle, setNewTitle] = useState('')  // 新建对话标题

  // 首次加载对话列表
  useEffect(() => { loadConvs() }, [])

  /** 发送消息: 输入非空 → sendMessage → 清空输入框 */
  const handleSend = () => {
    if (!input.trim()) return
    sendMessage(input.trim())
    setInput('')
  }

  return (
    <Layout style={{ height: '100vh' }}>
      {/* ===== 顶栏: 导航 + 用户信息 ===== */}
      <Header style={{ background:'#fff', padding:'0 24px', display:'flex', justifyContent:'space-between',
                       alignItems:'center', borderBottom:'1px solid #f0f0f0', height:48 }}>
        <Space>
          <span style={{ fontSize:16, fontWeight:'bold', color:'#1677ff' }}>KnowBase</span>
          {isAdmin && (
            <Button type="link" icon={<SettingOutlined />} onClick={() => nav('/admin')}>
              管理后台
            </Button>
          )}
        </Space>
        <Space>
          <span>{user?.username}</span>
          <Button type="text" icon={<LogoutOutlined />} onClick={logout}>退出</Button>
        </Space>
      </Header>
      <Layout>
      {/* ===== 左栏: 历史对话列表 ===== */}
      <Sider width={260} style={{ background:'#fff', borderRight:'1px solid #f0f0f0', overflow:'auto' }}>
        <div style={{ padding:12 }}>
          <Button type="primary" icon={<PlusOutlined />} block onClick={() => setNewConvOpen(true)}>
            新建对话
          </Button>
        </div>
        <List dataSource={convs} renderItem={(c: any) => (
          <List.Item
            onClick={() => selectConv(c)}  // 点击选中对话
            style={{ cursor:'pointer', padding:'8px 16px',
                     background: currentConv?.id === c.id ? '#e6f4ff' : 'transparent' }}
            actions={[
              <Popconfirm key="del" title="确定删除?" onConfirm={() => deleteConv(c.id)}>
                <Button type="text" icon={<DeleteOutlined />} size="small" />
              </Popconfirm>
            ]}>
            <Typography.Text ellipsis style={{ maxWidth:180 }}>{c.title}</Typography.Text>
          </List.Item>
        )} />
      </Sider>

      {/* ===== 中栏: 消息展示 + 输入框 ===== */}
      <Content style={{ display:'flex', flexDirection:'column' }}>
        {/* 消息滚动区 */}
        <div style={{ flex:1, overflow:'auto', padding:16 }}>
          {messages.map((m) => (
            <div key={m.id} style={{ marginBottom:12, textAlign: m.role === 'user' ? 'right' : 'left' }}>
              <div style={{ display:'inline-block', maxWidth:'70%', padding:'8px 14px', borderRadius:8,
                background: m.role === 'user' ? '#1677ff' : '#f5f5f5',
                color: m.role === 'user' ? '#fff' : '#000' }}>
                {m.content}
              </div>
            </div>
          ))}
          {/* 流式输出中: 显示部分内容或"思考中..." */}
          {streaming && (
            <div style={{ textAlign:'left' }}>
              <div style={{ display:'inline-block', maxWidth:'70%', padding:'8px 14px',
                            borderRadius:8, background:'#f5f5f5' }}>
                {streamingText || '思考中...'}
              </div>
            </div>
          )}
        </div>

        {/* 底部输入框: streaming 时禁用，防止重复发送 */}
        <div style={{ padding:'12px 16px', borderTop:'1px solid #f0f0f0' }}>
          <Input.Search value={input} onChange={(e) => setInput(e.target.value)}
            onSearch={handleSend} placeholder="输入问题..." enterButton="发送" size="large"
            disabled={streaming} />
        </div>
      </Content>
      </Layout>

      {/* ===== 新建对话 Modal ===== */}
      <Modal open={newConvOpen} title="新建对话"
        onCancel={() => setNewConvOpen(false)}
        onOk={async () => { await createConv(newTitle || '新对话'); setNewConvOpen(false); setNewTitle('') }}>
        <Input placeholder="对话标题(可选)" value={newTitle}
               onChange={(e) => setNewTitle(e.target.value)} />
      </Modal>
    </Layout>
  )
}
