import { useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../../services/api';
import { useAuth } from '../../contexts/AuthContext';
import { clsx } from 'clsx';
import {
  ChevronLeft,
  Plus,
  FileText,
  Shield,
  Activity,
  Loader2,
  GitBranch,
  Edit as EditIcon,
  Trash2 as TrashIcon,
} from 'lucide-react';
import { formatDistanceToNow } from 'date-fns';
import { toast } from 'react-hot-toast';
import { LoadingSpinner } from '../../components/ui/LoadingSpinner';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';

interface Case {
  id: string;
  case_number: string;
  title: string;
  description: string | null;
  status: string;
  risk_level: string | null;
  risk_score: number | null;
  risk_assessment: any;
  tags: string[];
  priority: number;
  due_date: string | null;
  creator_id: string;
  assignee_id: string | null;
  creator_name: string | null;
  assignee_name: string | null;
  evidence: any[];
  analysis_count: number;
  notes_count: number;
  created_at: string;
  updated_at: string;
  closed_at: string | null;
}

interface Evidence {
  id: string;
  evidence_type: string;
  source: string;
  raw_content: any;
  normalized_content: any;
  provenance: any;
  file_path: string | null;
  file_hash: string | null;
  file_size: number | null;
  mime_type: string | null;
  submitted_by: string;
  submitted_at: string;
  processed_at: string | null;
  processing_status: string;
  processing_error: string | null;
  analysis_results: any[];
}

interface Note {
  id: string;
  content: string;
  note_type: string;
  metadata: any;
  is_private: boolean;
  author_id: string;
  author_name: string;
  created_at: string;
  updated_at: string;
}

interface TimelineEvent {
  id: string;
  event_type: string;
  event_title: string;
  event_description: string | null;
  actor_name: string | null;
  metadata: any;
  created_at: string;
}

const caseSchema = z.object({
  title: z.string().min(1, 'Title is required').max(500),
  description: z.string().optional(),
  status: z.enum(['open', 'triage', 'investigating', 'closed', 'false_positive']),
  risk_level: z.enum(['critical', 'high', 'medium', 'low', 'informational']),
  tags: z.array(z.string()),
  priority: z.number(),
  due_date: z.string().optional(),
  assignee_id: z.string().optional(),
});

type CaseFormData = z.infer<typeof caseSchema>;

const noteSchema = z.object({
  content: z.string().min(1, 'Note cannot be empty'),
  note_type: z.enum(['general', 'finding', 'hypothesis', 'action_item']),
  metadata: z.record(z.string(), z.any()),
  is_private: z.boolean(),
});

type NoteFormData = z.infer<typeof noteSchema>;

interface TabProps {
  caseId: string;
}

function CaseHeader({ caseData, onRefresh }: TabProps & { caseData: Case; onRefresh: () => void }) {
  const { user: _user } = useAuth();
  const queryClient = useQueryClient();
  const [isEditing, setIsEditing] = useState(false);
  const [, setShowDeleteConfirm] = useState(false);

  const updateMutation = useMutation({
    mutationFn: (data: Partial<CaseFormData>) => api.updateCase(caseData.id, data),
    onSuccess: (updated) => {
      queryClient.setQueryData(['case', caseData.id], updated.data);
      queryClient.invalidateQueries({ queryKey: ['cases'] });
      toast.success('Case updated');
      setIsEditing(false);
      onRefresh();
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.error?.message || 'Failed to update case');
    },
  });

  const form = useForm<CaseFormData>({
    resolver: zodResolver(caseSchema),
    defaultValues: {
      title: caseData.title,
      description: caseData.description || '',
      status: caseData.status as CaseFormData['status'],
      risk_level: (caseData.risk_level || 'medium') as CaseFormData['risk_level'],
      tags: caseData.tags ?? [],
      priority: caseData.priority ?? 0,
      due_date: caseData.due_date ?? '',
      assignee_id: caseData.assignee_id ?? '',
    },
  });

  const handleSubmit = (data: CaseFormData) => {
    updateMutation.mutate(data);
  };

  if (isEditing) {
    return (
      <form onSubmit={form.handleSubmit(handleSubmit)} className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold">Edit Case</h2>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => setIsEditing(false)}
              className="btn-secondary"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="btn-primary"
              disabled={updateMutation.isPending}
            >
              {updateMutation.isPending ? 'Saving...' : 'Save'}
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="label">Title</label>
            <input
              {...form.register('title')}
              className="input"
            />
          </div>
          <div>
            <label className="label">Status</label>
            <select {...form.register('status')} className="input">
              <option value="open">Open</option>
              <option value="triage">Triage</option>
              <option value="investigating">Investigating</option>
              <option value="closed">Closed</option>
              <option value="false_positive">False Positive</option>
            </select>
          </div>
        </div>

        <div>
          <label className="label">Description</label>
          <textarea
            {...form.register('description')}
            rows={3}
            className="input"
          />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="label">Risk Level</label>
            <select {...form.register('risk_level')} className="input">
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
              <option value="informational">Informational</option>
            </select>
          </div>
          <div>
            <label className="label">Priority</label>
            <input
              {...form.register('priority', { valueAsNumber: true })}
              type="number"
              className="input"
            />
          </div>
        </div>

        <div>
          <label className="label">Tags (comma separated)</label>
          <input
            {...form.register('tags', {
              setValueAs: (value: string) => value.split(',').map(t => t.trim()).filter(Boolean),
            })}
            className="input"
            placeholder="phishing, credential_harvesting, paypal"
          />
        </div>

        <div className="flex gap-2 pt-4">
          <button type="button" onClick={() => setIsEditing(false)} className="btn-secondary">
            Cancel
          </button>
          <button type="submit" className="btn-primary" disabled={updateMutation.isPending}>
            {updateMutation.isPending ? 'Saving...' : 'Save Changes'}
          </button>
        </div>
      </form>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-sentinel-100 dark:bg-sentinel-900/30 flex items-center justify-center">
            <Shield className="w-6 h-6 text-sentinel-600 dark:text-sentinel-400" />
          </div>
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100">{caseData.title}</h1>
              <span className={clsx(
                'badge',
                caseData.risk_level === 'critical' && 'badge-critical',
                caseData.risk_level === 'high' && 'badge-high',
                caseData.risk_level === 'medium' && 'badge-medium',
                caseData.risk_level === 'low' && 'badge-low',
                caseData.risk_level === 'informational' && 'badge-info',
              )}>
                {caseData.risk_level?.toUpperCase() || 'UNKNOWN'}
              </span>
            </div>
            <p className="text-slate-500 dark:text-slate-400 mt-1">{caseData.case_number}</p>
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => setIsEditing(true)}
            className="btn-secondary"
          >
            <EditIcon className="w-4 h-4 mr-2" />
            Edit
          </button>
          <Link to={`/cases/${caseData.id}/edit`} className="btn-secondary">
            <FileText className="w-4 h-4 mr-2" />
            Details
          </Link>
          <button
            onClick={() => setShowDeleteConfirm(true)}
            className="btn-danger"
          >
            <TrashIcon className="w-4 h-4 mr-2" />
            Delete
          </button>
        </div>
      </div>

      {/* Key Info */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="stat-card">
          <p className="stat-label">Status</p>
          <p className="stat-value">
            <span className={clsx(
              'badge',
              caseData.status === 'open' && 'badge-info',
              caseData.status === 'triage' && 'badge-medium',
              caseData.status === 'investigating' && 'badge-medium',
              caseData.status === 'closed' && 'badge-low',
              caseData.status === 'false_positive' && 'badge-info',
            )}>
              {caseData.status.replace('_', ' ')}
            </span>
          </p>
        </div>
        <div className="stat-card">
          <p className="stat-label">Risk Score</p>
          <p className="stat-value">{caseData.risk_score !== null ? caseData.risk_score : 'N/A'}</p>
        </div>
        <div className="stat-card">
          <p className="stat-label">Priority</p>
          <p className="stat-value">{caseData.priority}</p>
        </div>
        <div className="stat-card">
          <p className="stat-label">Assignee</p>
          <p className="stat-value">{caseData.assignee_name || 'Unassigned'}</p>
        </div>
      </div>

      {caseData.tags.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {caseData.tags.map((tag) => (
            <span key={tag} className="badge-info">{tag}</span>
          ))}
        </div>
      )}

      {caseData.description && (
        <div className="prose dark:prose-invert max-w-none">
          <p>{caseData.description}</p>
        </div>
      )}
    </div>
  );
}

function EvidenceTab({ caseId }: TabProps) {
  const { data, isLoading } = useQuery({
    queryKey: ['case-evidence', caseId],
    queryFn: () => api.getCaseEvidence(caseId),
  });

  if (isLoading) return <LoadingSpinner />;

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h2 className="text-lg font-semibold">Evidence ({data?.data?.length || 0})</h2>
      </div>

      {data?.data?.map((ev: Evidence) => (
        <div key={ev.id} className="card p-4 border border-slate-200 dark:border-slate-700">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <span className={clsx(
                'badge',
                ev.evidence_type === 'url' && 'badge-info',
                ev.evidence_type === 'email' && 'badge-medium',
                ev.evidence_type === 'sms' && 'badge-high',
                ev.evidence_type === 'transaction' && 'badge-low',
              )}>
                {ev.evidence_type}
              </span>
              <span className="text-sm text-slate-600 dark:text-slate-400">
                {ev.source}
              </span>
              <span className={clsx(
                'badge',
                ev.processing_status === 'completed' && 'badge-low',
                ev.processing_status === 'processing' && 'badge-medium',
                ev.processing_status === 'pending' && 'badge-info',
                ev.processing_status === 'failed' && 'badge-high',
              )}>
                {ev.processing_status}
              </span>
            </div>
            <div className="text-sm text-slate-500 dark:text-slate-400">
              {formatDistanceToNow(new Date(ev.submitted_at), { addSuffix: true })}
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}

function TimelineTab({ caseId }: TabProps) {
  const { data, isLoading } = useQuery({
    queryKey: ['case-timeline', caseId],
    queryFn: () => api.getCaseTimeline(caseId),
  });

  if (isLoading) return <LoadingSpinner />;

  return (
    <div className="space-y-4">
      {data?.data?.map((event: TimelineEvent) => (
        <div key={event.id} className="flex gap-4">
          <div className="flex flex-col items-center">
            <div className="w-2 h-2 rounded-full bg-sentinel-500" />
            <div className="w-0.5 h-full bg-slate-200 dark:bg-slate-700" />
          </div>
          <div className="flex-1">
            <div className="flex items-center gap-2">
              <h4 className="font-medium text-slate-900 dark:text-slate-100">{event.event_title}</h4>
              <span className="text-xs text-slate-500 dark:text-slate-400">
                {formatDistanceToNow(new Date(event.created_at), { addSuffix: true })}
              </span>
            </div>
            <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">{event.event_description || 'No description'}</p>
            {event.actor_name && (
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">By {event.actor_name}</p>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}

function NotesTab({ caseId }: TabProps) {
  const queryClient = useQueryClient();
  const [showAddNote, setShowAddNote] = useState(false);

  const { data, isLoading } = useQuery({
    queryKey: ['case-notes', caseId],
    queryFn: () => api.getCaseNotes(caseId),
  });

  const addMutation = useMutation({
    mutationFn: (data: NoteFormData) => api.addCaseNote(caseId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['case-notes', caseId] });
      toast.success('Note added');
      setShowAddNote(false);
    },
  });

  const form = useForm<NoteFormData>({
    resolver: zodResolver(noteSchema),
    defaultValues: { note_type: 'general' },
  });

  if (isLoading) return <LoadingSpinner />;

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h2 className="text-lg font-semibold">Analyst Notes</h2>
        <button onClick={() => setShowAddNote(true)} className="btn-primary">
          <Plus className="w-4 h-4 mr-2" />
          Add Note
        </button>
      </div>

      {showAddNote && (
        <form onSubmit={form.handleSubmit((data) => addMutation.mutate(data))} className="card p-4 space-y-4">
          <div>
            <label className="label">Note Type</label>
            <select {...form.register('note_type')} className="input">
              <option value="general">General</option>
              <option value="finding">Finding</option>
              <option value="hypothesis">Hypothesis</option>
              <option value="action_item">Action Item</option>
            </select>
          </div>
          <div>
            <label className="label">Content (Markdown supported)</label>
            <textarea {...form.register('content')} rows={4} className="input font-mono text-sm" />
          </div>
          <div className="flex items-center gap-2">
            <label className="flex items-center gap-2 cursor-pointer">
              <input {...form.register('is_private')} type="checkbox" className="w-4 h-4 rounded border-slate-300 text-sentinel-600 focus:ring-sentinel-500" />
              <span className="text-sm">Private (only visible to you)</span>
            </label>
          </div>
          <div className="flex gap-2">
            <button type="submit" className="btn-primary" disabled={addMutation.isPending}>
              {addMutation.isPending ? 'Adding...' : 'Add Note'}
            </button>
            <button type="button" onClick={() => setShowAddNote(false)} className="btn-secondary">Cancel</button>
          </div>
        </form>
      )}

      <div className="space-y-4">
        {data?.data?.map((note: Note) => (
          <div key={note.id} className="card p-4">
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-2">
                  <span className="font-medium text-slate-900 dark:text-slate-100">{note.author_name}</span>
                  <span className="text-xs text-slate-500 dark:text-slate-400">{formatDistanceToNow(new Date(note.created_at), { addSuffix: true })}</span>
                  {note.note_type !== 'general' && (
                    <span className={clsx(
                      'badge',
                      note.note_type === 'finding' && 'badge-high',
                      note.note_type === 'hypothesis' && 'badge-medium',
                      note.note_type === 'action_item' && 'badge-info',
                    )}>
                      {note.note_type}
                    </span>
                  )}
                  {note.is_private && <span className="badge-info">Private</span>}
                </div>
                <div className="prose dark:prose-invert max-w-none text-sm">
                  {note.content}
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function GraphTab({ caseId }: TabProps) {
  const { data, isLoading } = useQuery({
    queryKey: ['case-graph', caseId],
    queryFn: () => api.getCaseGraph(caseId),
  });

  if (isLoading) return <LoadingSpinner />;

  return (
    <div className="card h-96">
      <div className="card-header">
        <h2 className="text-lg font-semibold">Case Graph</h2>
      </div>
      <div className="card-body h-full">
        {data?.data?.nodes?.length > 0 ? (
          <div className="h-full flex items-center justify-center text-slate-500 dark:text-slate-400">
            Graph visualization would be rendered here (React Flow)
            <br />
            <span className="text-sm">{data.data.nodes.length} nodes, {data.data.relationships.length} relationships</span>
          </div>
        ) : (
          <div className="h-full flex items-center justify-center text-slate-500 dark:text-slate-400">
            No graph data for this case
          </div>
        )}
      </div>
    </div>
  );
}

function RiskTab({ caseData }: { caseData: Case }) {
  const risk = caseData?.risk_assessment;

  if (!risk) return <div className="card p-6 text-center">No risk assessment available</div>;

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="stat-card">
          <p className="stat-label">Risk Score</p>
          <p className="stat-value text-4xl">{risk.score}</p>
          <p className="stat-trend">
            <span className={clsx(
              risk.level === 'critical' && 'text-red-600',
              risk.level === 'high' && 'text-orange-600',
              risk.level === 'medium' && 'text-yellow-600',
              risk.level === 'low' && 'text-green-600',
            )}>
              {risk.level.toUpperCase()}
            </span>
          </p>
        </div>
        <div className="stat-card">
          <p className="stat-label">Uncertainty</p>
          <p className="stat-value">{(risk.uncertainty * 100).toFixed(1)}%</p>
        </div>
        <div className="stat-card">
          <p className="stat-label">Evidence Coverage</p>
          <p className="stat-value">{(risk.evidence_coverage * 100).toFixed(1)}%</p>
        </div>
        <div className="stat-card">
          <p className="stat-label">Total Analyses</p>
          <p className="stat-value">{risk.total_analyses}</p>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h2 className="text-lg font-semibold">Contributing Factors</h2>
        </div>
        <div className="card-body">
          <div className="space-y-4">
            {risk.factors?.map((factor: any, i: number) => (
              <div key={i} className="flex items-center justify-between p-4 bg-slate-50 dark:bg-slate-800/50 rounded-lg">
                <div>
                  <p className="font-medium capitalize">{factor.category.replace('_', ' ')}</p>
                  <p className="text-sm text-slate-500 dark:text-slate-400">{factor.count} indicators</p>
                </div>
                <div className="text-right">
                  <p className="text-2xl font-bold text-sentinel-600">{factor.contribution.toFixed(1)}</p>
                  <p className="text-sm text-slate-500">Weight: {(factor.weight * 100).toFixed(0)}%</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h2 className="text-lg font-semibold">Recommendations</h2>
        </div>
        <div className="card-body">
          <ul className="space-y-2">
            {risk.recommendations?.map((rec: string, i: number) => (
              <li key={i} className="flex items-start gap-2 text-sm text-slate-700 dark:text-slate-300">
                <span className="w-1.5 h-1.5 mt-2 rounded-full bg-sentinel-500 flex-shrink-0" />
                {rec}
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}

export function CaseDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { user: _user } = useAuth();
  const [activeTab, setActiveTab] = useState<'overview' | 'evidence' | 'timeline' | 'notes' | 'graph' | 'risk'>('overview');

  const { data: caseData, isLoading, error, refetch } = useQuery({
    queryKey: ['case', id],
    queryFn: () => api.getCase(id!),
    enabled: !!id,
  });

  if (isLoading) return <LoadingSpinner />;
  if (error || !caseData) return <div className="p-6 text-center text-red-600">Case not found</div>;

  const caseDataTyped = caseData.data as Case;

  const tabs = [
    { id: 'overview', label: 'Overview', icon: <FileText className="w-4 h-4" /> },
    { id: 'evidence', label: 'Evidence', icon: <FileText className="w-4 h-4" /> },
    { id: 'timeline', label: 'Timeline', icon: <Activity className="w-4 h-4" /> },
    { id: 'notes', label: 'Notes', icon: <FileText className="w-4 h-4" /> },
    { id: 'graph', label: 'Graph', icon: <GitBranch className="w-4 h-4" /> },
    { id: 'risk', label: 'Risk', icon: <Shield className="w-4 h-4" /> },
  ];

  return (
    <div className="space-y-6 animate-in">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Link to="/cases" className="p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800">
            <ChevronLeft className="w-5 h-5" />
          </Link>
          <div>
            <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100">{caseDataTyped.title}</h1>
            <div className="flex items-center gap-2 mt-1">
              <span className="text-sm font-mono text-slate-500 dark:text-slate-400">{caseDataTyped.case_number}</span>
              <span className={clsx(
                'badge',
                caseDataTyped.risk_level === 'critical' && 'badge-critical',
                caseDataTyped.risk_level === 'high' && 'badge-high',
                caseDataTyped.risk_level === 'medium' && 'badge-medium',
                caseDataTyped.risk_level === 'low' && 'badge-low',
                caseDataTyped.risk_level === 'informational' && 'badge-info',
              )}>
                {caseDataTyped.risk_level?.toUpperCase() || 'UNKNOWN'}
              </span>
            </div>
          </div>
        </div>
        <div className="flex gap-2">
          <button onClick={() => refetch()} className="btn-secondary">
            <Loader2 className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div className="border-b border-slate-200 dark:border-slate-700">
        <nav className="flex gap-1 px-4" aria-label="Case sections">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as any)}
              className={clsx(
                'px-4 py-3 text-sm font-medium transition-colors border-b-2 -mb-px',
                activeTab === tab.id
                  ? 'text-sentinel-600 dark:text-sentinel-400 border-sentinel-500'
                  : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-300 border-transparent'
              )}
            >
              <span className="flex items-center gap-2">
                {tab.icon}
                {tab.label}
              </span>
            </button>
          ))}
        </nav>
      </div>

      {activeTab === 'overview' && <CaseHeader caseId={id!} caseData={caseDataTyped} onRefresh={refetch} />}
      {activeTab === 'evidence' && <EvidenceTab caseId={id!} />}
      {activeTab === 'timeline' && <TimelineTab caseId={id!} />}
      {activeTab === 'notes' && <NotesTab caseId={id!} />}
      {activeTab === 'graph' && <GraphTab caseId={id!} />}
      {activeTab === 'risk' && <RiskTab caseData={caseDataTyped} />}
    </div>
  );
}

export default CaseDetailPage;