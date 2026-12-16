import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../../services/api';
import { clsx } from 'clsx';
import {
  BarChart3,
  TrendingUp,
  AlertTriangle,
  CheckCircle,
  Clock,
  RefreshCw,
  ChevronDown,
} from 'lucide-react';
import { format } from 'date-fns';
import { toast } from 'react-hot-toast';
import { LoadingSpinner } from '../../components/ui/LoadingSpinner';

interface ModelVersion {
  module_name: string;
  version: string;
  model_type: string;
  stage: string;
  metrics: {
    precision: number;
    recall: number;
    f1: number;
    pr_auc: number;
    roc_auc: number;
  };
  promoted_at: string | null;
  created_at: string;
}

interface ModelMetrics {
  module_name: string;
  version: string;
  period_days: number;
  prediction_count: number;
  prediction_distribution: Record<string, number>;
  avg_confidence: number;
  avg_latency_ms: number;
  p95_latency_ms: number;
  p99_latency_ms: number;
}

interface DriftReport {
  id: string;
  module_name: string;
  model_version: string;
  drift_type: string;
  feature_name: string | null;
  drift_score: number;
  threshold: number;
  is_drift_detected: boolean;
  reference_period_start: string;
  reference_period_end: string;
  current_period_start: string;
  current_period_end: string;
  details: any;
  created_at: string;
}

interface ModelListResponse {
  data: {
    module_name: string;
    versions: ModelVersion[];
  }[];
}

export function ModelMonitoringPage() {
  const queryClient = useQueryClient();
  const [selectedModule, setSelectedModule] = useState<string | null>(null);
  const [selectedVersion, setSelectedVersion] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'overview' | 'metrics' | 'drift' | 'versions'>('overview');

  const { data: modelsData, isLoading: modelsLoading } = useQuery<ModelListResponse>({
    queryKey: ['models'],
    queryFn: () => api.getModels(),
  });

  const { data: metricsData } = useQuery<ModelMetrics>({
    queryKey: ['model-metrics', selectedModule, selectedVersion],
    queryFn: () => api.getModelMetrics(selectedModule!, selectedVersion!, 7),
    enabled: !!selectedModule && !!selectedVersion,
  });

  const { data: driftData } = useQuery({
    queryKey: ['model-drift', selectedModule, selectedVersion],
    queryFn: () => api.getDriftReports(selectedModule || undefined, selectedVersion || undefined, 30),
    enabled: !!selectedModule,
  });

  const _promoteMutation = useMutation({
    mutationFn: (data: { module: string; version: string; stage: string }) =>
      api.promoteModel(data.module, data.version, { stage: data.stage, config: {} }),
    onSuccess: () => {
      toast.success('Model promoted');
      queryClient.invalidateQueries({ queryKey: ['models'] });
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.error?.message || 'Promotion failed');
    },
  });

  const modules = modelsData?.data || [];
  const allVersions = selectedModule
    ? modules.find(m => m.module_name === selectedModule)?.versions || []
    : [];

  if (modelsLoading) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {[1, 2, 3].map((i) => (
            <div key={i} className="card"><div className="h-32 bg-slate-200 dark:bg-slate-700 rounded"></div></div>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-in">
      {/* Header */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100">Model Monitoring</h1>
          <p className="text-slate-500 dark:text-slate-400 mt-1">
            Track model performance, drift, and manage deployments
          </p>
        </div>
      </div>

      {/* Module Selector */}
      <div className="card p-4">
        <div className="flex flex-wrap gap-4 items-center">
          <div className="flex items-center gap-4">
            <label className="label">Module</label>
            <select
              value={selectedModule || ''}
              onChange={(e) => {
                setSelectedModule(e.target.value || null);
                setSelectedVersion(null);
              }}
              className="input max-w-xs"
            >
              <option value="">Select a module</option>
              {modules.map((m) => (
                <option key={m.module_name} value={m.module_name}>
                  {m.module_name.replace('_', ' ')}
                </option>
              ))}
            </select>
          </div>

          {selectedModule && (
            <div className="flex items-center gap-4">
              <label className="label">Version</label>
              <select
                value={selectedVersion || ''}
                onChange={(e) => setSelectedVersion(e.target.value || null)}
                className="input max-w-xs"
              >
                <option value="">Select a version</option>
                {allVersions.map((v) => (
                  <option key={v.version} value={v.version}>
                    v{v.version} ({v.stage})
                  </option>
                ))}
              </select>
            </div>
          )}
        </div>
      </div>

      {!selectedModule ? (
        <div className="card p-12 text-center">
          <BarChart3 className="w-16 h-16 text-slate-400 mx-auto mb-4" />
          <h2 className="text-xl font-semibold text-slate-900 dark:text-slate-100">Select a Module</h2>
          <p className="text-slate-500 dark:text-slate-400 mt-2">
            Choose a module from the dropdown above to view model versions and metrics
          </p>
        </div>
      ) : !selectedVersion ? (
        <div className="card p-12 text-center">
          <BarChart3 className="w-16 h-16 text-slate-400 mx-auto mb-4" />
          <h2 className="text-xl font-semibold text-slate-900 dark:text-slate-100">Select a Version</h2>
          <p className="text-slate-500 dark:text-slate-400 mt-2">
            Choose a model version to view detailed metrics and drift reports
          </p>
        </div>
      ) : (
        <>
          {/* Tabs */}
          <div className="border-b border-slate-200 dark:border-slate-700">
            <nav className="flex gap-1 px-4" aria-label="Monitoring sections">
              {['overview', 'metrics', 'drift', 'versions'].map((tab) => (
                <button
                  key={tab}
                  onClick={() => setActiveTab(tab as any)}
                  className={clsx(
                    'px-4 py-3 text-sm font-medium transition-colors border-b-2 -mb-px',
                    activeTab === tab
                      ? 'text-sentinel-600 dark:text-sentinel-400 border-sentinel-500'
                      : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-300 border-transparent'
                  )}
                >
                  {tab.charAt(0).toUpperCase() + tab.slice(1)}
                </button>
              ))}
            </nav>
          </div>

          {activeTab === 'overview' && selectedVersion && (
            <ModelOverviewTab moduleName={selectedModule!} version={selectedVersion} />
          )}
          {activeTab === 'metrics' && metricsData && (
            <ModelMetricsTab metrics={metricsData.data} />
          )}
          {activeTab === 'drift' && driftData && (
            <DriftTab driftReports={driftData.data} />
          )}
          {activeTab === 'versions' && (
            <VersionsTab moduleName={selectedModule!} versions={allVersions} />
          )}
        </>
      )}
    </div>
  );
}

function ModelOverviewTab({ moduleName, version }: { moduleName: string; version: string }) {
  const queryClient = useQueryClient();

  const { data: modelData } = useQuery({
    queryKey: ['model-version', moduleName, version],
    queryFn: () => {
      const modules = queryClient.getQueryData<{ data: { module_name: string; versions: any[] }[] }>(['models']);
      const mod = modules?.data?.find(m => m.module_name === moduleName);
      return mod?.versions.find((v: any) => v.version === version);
    },
  });

  const promoteMutation = useMutation({
    mutationFn: (stage: string) => api.promoteModel(moduleName, version, { stage, config: {} }),
    onSuccess: () => {
      toast.success('Model promoted');
      queryClient.invalidateQueries({ queryKey: ['models'] });
    },
  });

  const model = modelData?.data;
  if (!model) return <LoadingSpinner />;

  return (
    <div className="space-y-6">
      {/* Model Info */}
      <div className="card">
        <div className="card-header flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold">{moduleName.replace('_', ' ')}</h2>
            <p className="text-slate-500 dark:text-slate-400">v{version} • {model.model_type}</p>
          </div>
          <div className="flex items-center gap-2">
            <span className={clsx('badge', getStageColor(model.stage))}>
              {model.stage.toUpperCase()}
            </span>
            <select
              value={model.stage}
              onChange={(e) => promoteMutation.mutate(e.target.value)}
              disabled={promoteMutation.isPending}
              className="input max-w-xs"
            >
              <option value="development">Development</option>
              <option value="staging">Staging</option>
              <option value="production">Production</option>
              <option value="archived">Archived</option>
            </select>
          </div>
        </div>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <StatCard
          title="Precision"
          value={`${(model.metrics?.precision * 100).toFixed(1)}%`}
          icon={<CheckCircle className="w-5 h-5 text-green-600" />}
          color="text-green-600"
          bgColor="bg-green-100 dark:bg-green-900/30"
        />
        <StatCard
          title="Recall"
          value={`${(model.metrics?.recall * 100).toFixed(1)}%`}
          icon={<TrendingUp className="w-5 h-5 text-blue-600" />}
          color="text-blue-600"
          bgColor="bg-blue-100 dark:bg-blue-900/30"
        />
        <StatCard
          title="F1 Score"
          value={`${(model.metrics?.f1 * 100).toFixed(1)}%`}
          icon={<BarChart3 className="w-5 h-5 text-purple-600" />}
          color="text-purple-600"
          bgColor="bg-purple-100 dark:bg-purple-900/30"
        />
        <StatCard
          title="PR-AUC"
          value={`${(model.metrics?.pr_auc * 100).toFixed(1)}%`}
          icon={<BarChart3 className="w-5 h-5 text-sentinel-600" />}
          color="text-sentinel-600"
          bgColor="bg-sentinel-100 dark:bg-sentinel-900/30"
        />
      </div>

      {/* Metrics Detail */}
      <div className="card">
        <div className="card-header">
          <h2 className="text-lg font-semibold">Detailed Metrics</h2>
        </div>
        <div className="card-body">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <MetricDetail title="ROC-AUC" value={`${(model.metrics?.roc_auc * 100).toFixed(1)}%`} />
            <MetricDetail title="Precision" value={`${(model.metrics?.precision * 100).toFixed(1)}%`} />
            <MetricDetail title="Recall" value={`${(model.metrics?.recall * 100).toFixed(1)}%`} />
            <MetricDetail title="F1 Score" value={`${(model.metrics?.f1 * 100).toFixed(1)}%`} />
            <MetricDetail title="Model Type" value={model.model_type} />
            <MetricDetail title="Framework" value={model.framework || 'Unknown'} />
            <MetricDetail title="Created" value={format(new Date(model.created_at), 'MMM d, yyyy')} />
            <MetricDetail title="Promoted" value={model.promoted_at ? format(new Date(model.promoted_at), 'MMM d, yyyy') : 'Not promoted'} />
          </div>
        </div>
      </div>

      {/* Hyperparameters */}
      {model.hyperparameters && Object.keys(model.hyperparameters).length > 0 && (
        <div className="card">
          <div className="card-header">
            <h2 className="text-lg font-semibold">Hyperparameters</h2>
          </div>
          <div className="card-body">
            <pre className="bg-slate-100 dark:bg-slate-800 p-4 rounded-lg text-sm overflow-x-auto">
              {JSON.stringify(model.hyperparameters, null, 2)}
            </pre>
          </div>
        </div>
      )}
    </div>
  );
}

function ModelMetricsTab({ metrics }: { metrics: ModelMetrics }) {
  return (
    <div className="space-y-6">
      {/* Prediction Distribution */}
      <div className="card">
        <div className="card-header">
          <h2 className="text-lg font-semibold">Prediction Distribution (Last {metrics.period_days} days)</h2>
        </div>
        <div className="card-body">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {Object.entries(metrics.prediction_distribution).map(([label, count]) => (
              <div key={label} className="card p-4">
                <p className="text-sm text-slate-500 dark:text-slate-400 capitalize">{label}</p>
                <p className="text-3xl font-bold text-slate-900 dark:text-slate-100 mt-1">{count.toLocaleString()}</p>
                <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
                  {((count / metrics.prediction_count) * 100).toFixed(1)}%
                </p>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Latency Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <StatCard title="Avg Latency" value={`${metrics.avg_latency_ms}ms`} icon={<Clock className="w-5 h-5 text-sentinel-600" />} color="text-sentinel-600" bgColor="bg-sentinel-100 dark:bg-sentinel-900/30" />
        <StatCard title="P95 Latency" value={`${metrics.p95_latency_ms}ms`} icon={<TrendingUp className="w-5 h-5 text-orange-600" />} color="text-orange-600" bgColor="bg-orange-100 dark:bg-orange-900/30" />
        <StatCard title="P99 Latency" value={`${metrics.p99_latency_ms}ms`} icon={<AlertTriangle className="w-5 h-5 text-red-600" />} color="text-red-600" bgColor="bg-red-100 dark:bg-red-900/30" />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <StatCard title="Avg Confidence" value={`${(metrics.avg_confidence * 100).toFixed(1)}%`} icon={<CheckCircle className="w-5 h-5 text-green-600" />} color="text-green-600" bgColor="bg-green-100 dark:bg-green-900/30" />
        <StatCard title="Total Predictions" value={metrics.prediction_count.toLocaleString()} icon={<BarChart3 className="w-5 h-5 text-blue-600" />} color="text-blue-600" bgColor="bg-blue-100 dark:bg-blue-900/30" />
      </div>

      {/* Latency Distribution Placeholder */}
      <div className="card">
        <div className="card-header">
          <h2 className="text-lg font-semibold">Latency Distribution</h2>
        </div>
        <div className="card-body h-64 flex items-center justify-center text-slate-500">
          Latency histogram would be rendered here (Recharts)
        </div>
      </div>
    </div>
  );
}

function DriftTab({ driftReports }: { driftReports: DriftReport[] }) {
  const detectedDrifts = driftReports.filter(r => r.is_drift_detected);
  const allDrifts = driftReports;

  return (
    <div className="space-y-6">
      {/* Summary */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <StatCard title="Total Checks" value={allDrifts.length} icon={<BarChart3 className="w-5 h-5 text-sentinel-600" />} color="text-sentinel-600" bgColor="bg-sentinel-100 dark:bg-sentinel-900/30" />
        <StatCard title="Drift Detected" value={detectedDrifts.length} icon={<AlertTriangle className="w-5 h-5 text-red-600" />} color="text-red-600" bgColor="bg-red-100 dark:bg-red-900/30" />
        <StatCard title="Clean" value={allDrifts.length - detectedDrifts.length} icon={<CheckCircle className="w-5 h-5 text-green-600" />} color="text-green-600" bgColor="bg-green-100 dark:bg-green-900/30" />
      </div>

      {/* Drift Reports Table */}
      <div className="card">
        <div className="card-header">
          <h2 className="text-lg font-semibold">Drift Reports</h2>
        </div>
        <div className="card-body p-0">
          <div className="overflow-x-auto">
            <table className="table">
              <thead>
                <tr>
                  <th>Module</th>
                  <th>Version</th>
                  <th>Type</th>
                  <th>Feature</th>
                  <th>Drift Score</th>
                  <th>Threshold</th>
                  <th>Status</th>
                  <th>Period</th>
                </tr>
              </thead>
              <tbody>
                {allDrifts.map((r) => (
                  <tr key={r.id}>
                    <td className="font-mono text-sm">{r.module_name}</td>
                    <td className="text-sm">{r.model_version}</td>
                    <td>
                      <span className={clsx(
                        'badge',
                        r.drift_type === 'feature_drift' && 'badge-info',
                        r.drift_type === 'target_drift' && 'badge-high',
                        r.drift_type === 'concept_drift' && 'badge-critical',
                      )}>
                        {r.drift_type.replace('_', ' ')}
                      </span>
                    </td>
                    <td className="font-mono text-sm">{r.feature_name || 'N/A'}</td>
                    <td className="font-mono text-sm">{r.drift_score.toFixed(4)}</td>
                    <td className="text-sm">{r.threshold.toFixed(4)}</td>
                    <td>
                      <span className={clsx(
                        'badge',
                        r.is_drift_detected ? 'badge-critical' : 'badge-low'
                      )}>
                        {r.is_drift_detected ? 'DRIFT DETECTED' : 'OK'}
                      </span>
                    </td>
                    <td className="text-sm text-slate-500">
                      {format(new Date(r.current_period_start), 'MMM d')} - {format(new Date(r.current_period_end), 'MMM d')}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}

function VersionsTab({ moduleName, versions }: { moduleName: string; versions: any[] }) {
  const promoteMutation = useMutation({
    mutationFn: (data: { version: string; stage: string }) =>
      api.promoteModel(moduleName, data.version, { stage: data.stage, config: {} }),
    onSuccess: () => {
      toast.success('Model promoted');
    },
  });

  return (
    <div className="space-y-4">
      <div className="card">
        <div className="card-header">
          <h2 className="text-lg font-semibold">All Versions</h2>
        </div>
        <div className="card-body p-0">
          <div className="overflow-x-auto">
            <table className="table">
              <thead>
                <tr>
                  <th>Version</th>
                  <th>Type</th>
                  <th>Framework</th>
                  <th>Stage</th>
                  <th>Precision</th>
                  <th>Recall</th>
                  <th>F1</th>
                  <th>PR-AUC</th>
                  <th>Created</th>
                  <th>Promoted</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {versions.map((v) => (
                  <tr key={v.version}>
                    <td className="font-mono font-medium">v{v.version}</td>
                    <td>{v.model_type}</td>
                    <td>{v.framework || 'N/A'}</td>
                    <td>
                      <span className={clsx('badge', getStageColor(v.stage))}>
                        {v.stage}
                      </span>
                    </td>
                    <td className="font-mono text-sm">{(v.metrics?.precision * 100).toFixed(1)}%</td>
                    <td className="font-mono text-sm">{(v.metrics?.recall * 100).toFixed(1)}%</td>
                    <td className="font-mono text-sm">{(v.metrics?.f1 * 100).toFixed(1)}%</td>
                    <td className="font-mono text-sm">{(v.metrics?.pr_auc * 100).toFixed(1)}%</td>
                    <td className="text-sm text-slate-500">{format(new Date(v.created_at), 'MMM d, yyyy')}</td>
                    <td className="text-sm text-slate-500">
                      {v.promoted_at ? format(new Date(v.promoted_at), 'MMM d, yyyy') : '—'}
                    </td>
                    <td>
                      <div className="flex items-center gap-2">
                        <select
                          value={v.stage}
                          onChange={(e) => promoteMutation.mutate({ version: v.version, stage: e.target.value })}
                          className="input max-w-xs text-sm py-1"
                        >
                          <option value="development">Development</option>
                          <option value="staging">Staging</option>
                          <option value="production">Production</option>
                          <option value="archived">Archived</option>
                        </select>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}

function StatCard({ title, value, icon, color, bgColor }: { title: string; value: string | number; icon: React.ReactNode; color: string; bgColor: string }) {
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
    </div>
  );
}

function MetricDetail({ title, value }: { title: string; value: string }) {
  return (
    <div className="p-4 bg-slate-50 dark:bg-slate-800/50 rounded-lg">
      <p className="text-sm text-slate-500 dark:text-slate-400">{title}</p>
      <p className="text-lg font-bold text-slate-900 dark:text-slate-100 mt-1">{value}</p>
    </div>
  );
}

function getStageColor(stage: string): string {
  switch (stage) {
    case 'production': return 'badge-low';
    case 'staging': return 'badge-medium';
    case 'development': return 'badge-info';
    case 'archived': return 'badge-high';
    default: return 'badge-info';
  }
}

export default ModelMonitoringPage;