import { useQuery } from '@tanstack/react-query';
import { api } from '../../services/api';
import { clsx } from 'clsx';
import {
  Shield,
  FileText,
  AlertTriangle,
  Activity,
  TrendingUp,
  TrendingDown,
  RefreshCw,
  Link,
} from 'lucide-react';
import { formatDistanceToNow } from 'date-fns';

interface DashboardMetrics {
  totalEventsAnalyzed: number;
  activeInvestigations: number;
  highRiskAlerts: number;
  threatCategories: { category: string; count: number }[];
  detectionTrends: { date: string; count: number }[];
  investigationActivity: { id: string; title: string; status: string; updated_at: string; risk?: string }[];
  connectedThreatClusters: number;
  refetching?: boolean;
}

interface StatCardProps {
  title: string;
  value: string | number;
  icon: React.ReactNode;
  trend?: { value: number; label: string };
  trendDirection?: 'up' | 'down';
  bgColor: string;
}

function StatCard({ title, value, icon, trend, trendDirection, bgColor }: StatCardProps) {
  return (
    <div className="stat-card">
      <div className="flex items-start justify-between">
        <div>
          <p className="stat-label">{title}</p>
          <p className="stat-value text-slate-900 dark:text-slate-100">{value}</p>
        </div>
        <div className={clsx('p-3 rounded-lg', bgColor)}>
          {icon}
        </div>
      </div>
      {trend && (
        <div className="stat-trend">
          <span className={clsx(trendDirection === 'up' ? 'trend-up' : 'trend-down')}>
            <TrendingUp className="w-3.5 h-3.5" />
            {trend.value}% {trend.label}
          </span>
        </div>
      )}
    </div>
  );
}

function MetricCard({ title, value, description, icon, color }: { title: string; value: string; description: string; icon: React.ReactNode; color: string }) {
  return (
    <div className="card p-5">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-slate-500 dark:text-slate-400">{title}</p>
          <p className="text-2xl font-bold text-slate-900 dark:text-slate-100 mt-1">{value}</p>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">{description}</p>
        </div>
        <div className={clsx('p-3 rounded-lg', `${color}10`)}>
          {icon}
        </div>
      </div>
    </div>
  );
}

export function DashboardPage() {
  const { data: metrics, isLoading, error, refetch } = useQuery<DashboardMetrics>({
    queryKey: ['dashboard-metrics'],
    queryFn: async () => {
      const response = await api.getSystemMetrics();
      return response.data;
    },
    refetchInterval: 30000,
  });

  if (isLoading) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="stat-card">
              <div className="h-4 bg-slate-200 dark:bg-slate-700 rounded w-3/4 mb-2"></div>
              <div className="h-8 bg-slate-200 dark:bg-slate-700 rounded w-1/2"></div>
            </div>
          ))}
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="card"><div className="h-64 bg-slate-200 dark:bg-slate-700 rounded"></div></div>
          <div className="card"><div className="h-64 bg-slate-200 dark:bg-slate-700 rounded"></div></div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="card p-6 text-center">
        <p className="text-red-600 dark:text-red-400">Failed to load dashboard metrics</p>
        <button onClick={() => refetch()} className="btn-primary mt-4">Retry</button>
      </div>
    );
  }

  const m = metrics!;

  return (
    <div className="space-y-6 animate-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100">Security Dashboard</h1>
          <p className="text-slate-500 dark:text-slate-400 mt-1">
            Real-time threat intelligence overview
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={() => refetch()}
            disabled={metrics?.refetching}
            className="btn-secondary flex items-center gap-2"
          >
            <RefreshCw className={clsx('w-4 h-4', metrics?.refetching && 'animate-spin')} />
            Refresh
          </button>
        </div>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
        <StatCard
          title="Events Analyzed"
          value={m.totalEventsAnalyzed?.toLocaleString() || '0'}
          icon={<Shield className="w-6 h-6 text-sentinel-600 dark:text-sentinel-400" />}
          trend={{ value: 12, label: 'vs last week' }}
          trendDirection="up"
                    bgColor="bg-sentinel-100 dark:bg-sentinel-900/30"
        />
        <StatCard
          title="Active Investigations"
          value={m.activeInvestigations?.toLocaleString() || '0'}
          icon={<FileText className="w-6 h-6 text-blue-600 dark:text-blue-400" />}
          trend={{ value: 5, label: 'vs last week' }}
          trendDirection="up"
          bgColor="bg-blue-100 dark:bg-blue-900/30"
        />
        <StatCard
          title="High-Risk Alerts"
          value={m.highRiskAlerts?.toLocaleString() || '0'}
          icon={<AlertTriangle className="w-6 h-6 text-red-600 dark:text-red-400" />}
          trend={{ value: 8, label: 'vs last week' }}
          trendDirection="down"
          bgColor="bg-red-100 dark:bg-red-900/30"
        />
        <StatCard
          title="Threat Clusters"
          value={m.connectedThreatClusters?.toLocaleString() || '0'}
          icon={<Activity className="w-6 h-6 text-purple-600 dark:text-purple-400" />}
          trend={{ value: 3, label: 'vs last week' }}
          trendDirection="up"
          bgColor="bg-purple-100 dark:bg-purple-900/30"
        />
      </div>

      {/* Charts & Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Threat Categories */}
        <div className="card">
          <div className="card-header">
            <h2 className="text-lg font-semibold text-slate-900 dark:text-slate-100">Threat Categories</h2>
          </div>
          <div className="card-body space-y-4">
            {m.threatCategories?.map((cat) => (
              <div key={cat.category} className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-3 h-3 rounded-full bg-sentinel-500" />
                  <span className="text-sm font-medium text-slate-700 dark:text-slate-300 capitalize">{cat.category}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-sm font-medium text-slate-900 dark:text-slate-100">{cat.count}</span>
                  <div className="w-32 h-2 bg-slate-200 dark:bg-slate-700 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-sentinel-500 rounded-full transition-all duration-500"
                      style={{ width: `${Math.min((cat.count / Math.max(...m.threatCategories?.map(c => c.count) || [1])) * 100, 100)}%` }}
                    />
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Detection Trends */}
        <div className="card">
          <div className="card-header flex items-center justify-between">
            <h2 className="text-lg font-semibold text-slate-900 dark:text-slate-100">Detection Trends (Last 7 Days)</h2>
            <span className="text-sm text-slate-500 dark:text-slate-400">
              {m.detectionTrends?.reduce((sum, d) => sum + d.count, 0) || 0} total detections
            </span>
          </div>
          <div className="card-body h-64">
            <div className="flex items-end justify-center h-full gap-2 px-2">
              {m.detectionTrends?.map((day, _i) => (
                <div key={day.date} className="flex-1 flex flex-col items-center">
                  <div
                    className="w-full bg-sentinel-500 rounded-t transition-all duration-300 hover:bg-sentinel-600"
                    style={{
                      height: `${Math.max((day.count / Math.max(...m.detectionTrends?.map(d => d.count) || [1])) * 100, 8)}%`,
                      minHeight: '8px',
                    }}
                    title={`${day.count} detections`}
                  />
                  <span className="text-xs text-slate-500 dark:text-slate-400 mt-2 capitalize">
                    {new Date(day.date).toLocaleDateString('en-US', { weekday: 'short' })}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Recent Activity & Quick Stats */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Recent Investigations */}
        <div className="lg:col-span-2 card">
          <div className="card-header flex items-center justify-between">
            <h2 className="text-lg font-semibold text-slate-900 dark:text-slate-100">Recent Investigations</h2>
            <Link to="/cases" className="text-sm text-sentinel-600 dark:text-sentinel-400 hover:underline">
              View all
            </Link>
          </div>
          <div className="card-body p-0">
            <div className="table-container">
              <table className="table">
                <thead>
                  <tr>
                    <th>Case</th>
                    <th>Status</th>
                    <th>Risk</th>
                    <th>Updated</th>
                    <th>Assignee</th>
                  </tr>
                </thead>
                <tbody>
                  {m.investigationActivity?.slice(0, 10).map((inv) => (
                    <tr key={inv.id}>
                      <td className="font-medium text-slate-900 dark:text-slate-100">
                        <Link to={`/cases/${inv.id}`} className="hover:underline">
                          {inv.title}
                        </Link>
                      </td>
                      <td>
                        <span className={clsx(
                          'badge',
                          inv.status === 'open' && 'badge-info',
                          inv.status === 'investigating' && 'badge-medium',
                          inv.status === 'closed' && 'badge-low',
                          inv.status === 'false_positive' && 'badge-info',
                        )}>
                          {inv.status.replace('_', ' ')}
                        </span>
                      </td>
                      <td>
                        <span className={clsx(
                          'badge',
                          inv.status === 'critical' && 'badge-critical',
                          inv.status === 'high' && 'badge-high',
                          inv.status === 'medium' && 'badge-medium',
                          inv.status === 'low' && 'badge-low',
                        )}>
                          {inv.risk || 'N/A'}
                        </span>
                      </td>
                      <td className="text-sm text-slate-500 dark:text-slate-400">
                        {formatDistanceToNow(new Date(inv.updated_at), { addSuffix: true })}
                      </td>
                      <td className="text-sm text-slate-500 dark:text-slate-400">—</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        {/* Quick Stats */}
        <div className="space-y-4">
          <MetricCard
            title="Detection Rate"
            value="94.2%"
            description="+2.1% vs last month"
            icon={<TrendingUp className="w-6 h-6 text-green-600" />}
            color="green"
          />
          <MetricCard
            title="False Positive Rate"
            value="3.1%"
            description="-0.8% vs last month"
            icon={<TrendingDown className="w-6 h-6 text-green-600" />}
            color="green"
          />
          <MetricCard
            title="Avg Response Time"
            value="4.2 min"
            description="+0.3 min vs last month"
            icon={<Activity className="w-6 h-6 text-sentinel-600" />}
            color="sentinel"
          />
          <MetricCard
            title="Model Accuracy"
            value="91.7%"
            description="Stable"
            icon={<Shield className="w-6 h-6 text-blue-600" />}
            color="blue"
          />
        </div>
      </div>
    </div>
  );
}

export default DashboardPage;