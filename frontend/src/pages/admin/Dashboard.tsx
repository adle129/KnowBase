import { useEffect, useState } from 'react'
import { Card, Col, Row, Statistic } from 'antd'
import { TeamOutlined, BookOutlined, FileOutlined, QuestionCircleOutlined } from '@ant-design/icons'
import client from '../../api/client'

export default function Dashboard() {
  const [data, setData] = useState<any>({})
  useEffect(() => { client.get('/dashboard/overview').then((r) => setData(r.data.data)) }, [])
  return (
    <div>
      <h2>数据概览</h2>
      <Row gutter={16}>
        <Col span={6}><Card><Statistic title="用户总数" value={data.total_users || 0} prefix={<TeamOutlined />} /></Card></Col>
        <Col span={6}><Card><Statistic title="知识库总数" value={data.total_kbs || 0} prefix={<BookOutlined />} /></Card></Col>
        <Col span={6}><Card><Statistic title="文档总数" value={data.total_documents || 0} prefix={<FileOutlined />} /></Card></Col>
        <Col span={6}><Card><Statistic title="今日提问" value={data.today_questions || 0} prefix={<QuestionCircleOutlined />} /></Card></Col>
      </Row>
    </div>
  )
}
