'use client'

import { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import { Card, Button } from '@/components/ui'
import styles from './page.module.css'

interface AnalyticsData {
  documents: {
    total_documents: number
    recent_uploads: number
    growth_rate: number
    by_category: Array<{ category: string; count: number }>
    by_language: Array<{ language: string; count: number }>
  }
  queries: {
    total_queries: number
    avg_confidence: number
    abstention_rate: number
    conversations_created: number
    avg_messages_per_conversation: number
  }
  users: {
    total_users: number
    active_users: number
    engagement_rate: number
  }
  trending: Array<{ keyword: string; count: number }>
}

export default function AnalyticsPage() {
  const router = useRouter()
  const [data, setData] = useState<AnalyticsData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string>('')
  const [timeRange, setTimeRange] = useState(30)

  useEffect(() => {
    loadAnalytics()
  }, [timeRange])

  const loadAnalytics = async () => {
    setLoading(true)
    setError('')

    try {
      const token = localStorage.getItem('token')
      if (!token) {
        router.push('/login')
        return
      }

      const response = await fetch(`/api/analytics/overview?days=${timeRange}`, {
        headers: {
          'Authorization': `Bearer ${token}`,
        },
      })

      if (response.status === 401) {
        router.push('/login')
        return
      }

      if (!response.ok) {
        throw new Error('Failed to load analytics')
      }

      const analyticsData = await response.json()
      setData(analyticsData)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load analytics')
    } finally {
      setLoading(false)
    }
  }

  const exportReport = async (format: 'pdf' | 'excel') => {
    try {
      const token = localStorage.getItem('token')
      const response = await fetch(
        `/api/analytics/export/report?format=${format}&days=${timeRange}`,
        {
          method: 'POST',
          headers: {
            'Authorization': `Bearer ${token}`,
          },
        }
      )

      if (!response.ok) throw new Error('Export failed')

      const blob = await response.blob()
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `analytics-${timeRange}d.${format === 'pdf' ? 'pdf' : 'xlsx'}`
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)
    } catch (err) {
      alert('Export failed: ' + (err instanceof Error ? err.message : 'Unknown error'))
    }
  }

  if (loading) {
    return (
      <main className={styles.container}>
        <div className={styles.loadingState}>
          <div className={styles.spinner}></div>
          <p className={styles.loadingText}>Loading analytics...</p>
        </div>
      </main>
    )
  }

  if (error) {
    return (
      <main className={styles.container}>
        <Card variant="elevated" className={styles.errorCard}>
          <Card.Header>
            <Card.Title>Error Loading Analytics</Card.Title>
          </Card.Header>
          <Card.Content>
            <p className={styles.errorMessage}>{error}</p>
            <Button onClick={loadAnalytics} variant="primary" size="lg">
              Retry
            </Button>
          </Card.Content>
        </Card>
      </main>
    )
  }

  if (!data) return null

  return (
    <main className={styles.container}>
      {/* Header */}
      <div className={styles.header}>
        <div className={styles.headerLeft}>
          <h1 className={styles.title}>Analytics Dashboard</h1>
          <p className={styles.subtitle}>Track your platform usage and performance</p>
        </div>
        <div className={styles.headerActions}>
          <select
            value={timeRange}
            onChange={(e) => setTimeRange(Number(e.target.value))}
            className={styles.timeSelect}
          >
            <option value={7}>Last 7 days</option>
            <option value={30}>Last 30 days</option>
            <option value={90}>Last 90 days</option>
            <option value={365}>Last year</option>
          </select>

          <Button onClick={() => exportReport('pdf')} variant="ghost" size="md">
            📄 Export PDF
          </Button>
          <Button onClick={() => exportReport('excel')} variant="ghost" size="md">
            📊 Export Excel
          </Button>
        </div>
      </div>

      {/* KPI Grid */}
      <div className={styles.kpiGrid}>
        <Card variant="outlined" className={styles.kpiCard}>
          <div className={styles.kpiIcon}>📚</div>
          <div className={styles.kpiContent}>
            <div className={styles.kpiLabel}>Total Documents</div>
            <div className={styles.kpiValue}>{data.documents.total_documents.toLocaleString()}</div>
            <div className={styles.kpiTrend}>+{data.documents.growth_rate.toFixed(1)}%</div>
          </div>
        </Card>

        <Card variant="outlined" className={styles.kpiCard}>
          <div className={styles.kpiIcon}>💬</div>
          <div className={styles.kpiContent}>
            <div className={styles.kpiLabel}>Total Queries</div>
            <div className={styles.kpiValue}>{data.queries.total_queries.toLocaleString()}</div>
            <div className={styles.kpiSubtitle}>{data.queries.conversations_created} conversations</div>
          </div>
        </Card>

        <Card variant="outlined" className={styles.kpiCard}>
          <div className={styles.kpiIcon}>🎯</div>
          <div className={styles.kpiContent}>
            <div className={styles.kpiLabel}>Avg Confidence</div>
            <div className={styles.kpiValue}>{(data.queries.avg_confidence * 100).toFixed(1)}%</div>
            <div className={styles.kpiSubtitle}>{data.queries.abstention_rate.toFixed(1)}% abstention</div>
          </div>
        </Card>

        <Card variant="outlined" className={styles.kpiCard}>
          <div className={styles.kpiIcon}>👥</div>
          <div className={styles.kpiContent}>
            <div className={styles.kpiLabel}>Active Users</div>
            <div className={styles.kpiValue}>{data.users.active_users.toLocaleString()}</div>
            <div className={styles.kpiSubtitle}>{data.users.engagement_rate.toFixed(1)}% engagement</div>
          </div>
        </Card>
      </div>

      {/* Charts Grid */}
      <div className={styles.chartsGrid}>
        {/* Documents by Category */}
        <Card variant="outlined" className={styles.chartCard}>
          <Card.Header>
            <Card.Title>Documents by Category</Card.Title>
          </Card.Header>
          <Card.Content>
            <div className={styles.barChart}>
              {data.documents.by_category.map((item) => (
                <div key={item.category} className={styles.barItem}>
                  <div className={styles.barLabel}>{item.category}</div>
                  <div className={styles.barContainer}>
                    <div
                      className={styles.barFill}
                      style={{
                        width: `${(item.count / data.documents.total_documents) * 100}%`,
                      }}
                    >
                      <span className={styles.barValue}>{item.count}</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </Card.Content>
        </Card>

        {/* Documents by Language */}
        <Card variant="outlined" className={styles.chartCard}>
          <Card.Header>
            <Card.Title>Documents by Language</Card.Title>
          </Card.Header>
          <Card.Content>
            <div className={styles.pieChart}>
              {data.documents.by_language.map((item, idx) => (
                <div key={item.language} className={styles.pieItem}>
                  <div
                    className={styles.pieColor}
                    style={{ background: ['#0066FF', '#00C9A7', '#F59E0B', '#EF4444'][idx] }}
                  ></div>
                  <div className={styles.pieLabel}>
                    {item.language.toUpperCase()}: {item.count} (
                    {((item.count / data.documents.total_documents) * 100).toFixed(1)}%)
                  </div>
                </div>
              ))}
            </div>
          </Card.Content>
        </Card>

        {/* Trending Topics */}
        <Card variant="outlined" className={`${styles.chartCard} ${styles.fullWidth}`}>
          <Card.Header>
            <Card.Title>🔥 Trending Topics</Card.Title>
            <Card.Description>Most queried keywords in the selected time range</Card.Description>
          </Card.Header>
          <Card.Content>
            <div className={styles.trendingGrid}>
              {data.trending.slice(0, 10).map((item) => (
                <div key={item.keyword} className={styles.trendingItem}>
                  <span className={styles.trendingKeyword}>{item.keyword}</span>
                  <span className={styles.trendingCount}>{item.count}</span>
                </div>
              ))}
            </div>
          </Card.Content>
        </Card>
      </div>
    </main>
  )
}
