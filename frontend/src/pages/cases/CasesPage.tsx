import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { api } from '../../services/api';
import { clsx } from 'clsx';
import {
  Plus,
  Search,
  ChevronDown,
  Edit,
  Trash2,
  Eye,
  FileText,
} from 'lucide-react';
import { formatDistanceToNow } from 'date-fns';
import { toast } from 'react-hot-toast';

interface Case {
  id: string;
  case_number: string;
  title: string;
  description: string | null;
  status: string;
  risk_level: string | null;
  risk_score: number | null;
  creator_name: string | null;
  assignee_name: string | null;
  evidence_count: number;
  analysis_count: number;
  created_at: string;
  updated_at: string;
}

interface CasesResponse {
  data: Case[];
  pagination: {
    page: number;
    page_size: number;
    total_items: number;
    total_pages: number;
    has_next: boolean;
    has_prev: boolean;
  };
  meta: any;
}

export function CasesPage() {
  const queryClient = useQueryClient();
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [riskFilter, setRiskFilter] = useState('');
  const [sort, setSort] = useState('-created_at');

  const PAGE_SIZE = 20;

  const { data, isLoading, error, refetch } = useQuery<CasesResponse>({
    queryKey: ['cases', page, PAGE_SIZE, search, statusFilter, riskFilter, sort],
    queryFn: async () => {
      const response = await api.getCases({
        page,
        page_size: PAGE_SIZE,
        sort,
        filter: {
          search,
          status: statusFilter,
          risk_level: riskFilter,
        },
      });
      return response.data;
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (caseId: string) => api.deleteCase(caseId),
    onSuccess: () => {
      toast.success('Case deleted');
      queryClient.invalidateQueries({ queryKey: ['cases'] });
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.error?.message || 'Failed to delete case');
    },
  });

  const statuses = ['open', 'triage', 'investigating', 'closed', 'false_positive'];
  const riskLevels = ['critical', 'high', 'medium', 'low', 'informational'];

  if (isLoading) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="flex items-center justify-between">
          <div className="h-6 bg-slate-200 dark:bg-slate-700 rounded w-1/4"></div>
          <div className="h-10 bg-slate-200 dark:bg-slate-700 rounded w-32"></div>
        </div>
        <div className="card"><div className="h-96 bg-slate-200 dark:bg-slate-700 rounded"></div></div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="card p-6 text-center">
        <p className="text-red-600 dark:text-red-400">Failed to load cases</p>
        <button onClick={() => refetch()} className="btn-primary mt-4">Retry</button>
      </div>
    );
  }

  const cases = data?.data || [];
  const pagination = data?.pagination;

  return (
    <div className="space-y-6 animate-in">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100">Investigations</h1>
          <p className="text-slate-500 dark:text-slate-400 mt-1">
            Manage and track investigation cases
          </p>
        </div>
        <Link to="/cases/new" className="btn-primary">
          <Plus className="w-4 h-4 mr-2" />
          New Case
        </Link>
      </div>

      {/* Filters */}
      <div className="card p-4">
        <div className="flex flex-col sm:flex-row gap-4">
          <div className="relative flex-1 max-w-md">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
            <input
              type="text"
              placeholder="Search by title, case number, tags..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="input pl-10"
            />
          </div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="input max-w-xs"
          >
            <option value="">All Statuses</option>
            {statuses.map((s) => (
              <option key={s} value={s}>{s.replace('_', ' ')}</option>
            ))}
          </select>
          <select
            value={riskFilter}
            onChange={(e) => setRiskFilter(e.target.value)}
            className="input max-w-xs"
          >
            <option value="">All Risk Levels</option>
            {riskLevels.map((r) => (
              <option key={r} value={r}>{r}</option>
            ))}
          </select>
          <select
            value={sort}
            onChange={(e) => setSort(e.target.value)}
            className="input max-w-xs"
          >
            <option value="-created_at">Newest First</option>
            <option value="created_at">Oldest First</option>
            <option value="-updated_at">Recently Updated</option>
            <option value="-risk_score">Highest Risk</option>
            <option value="risk_score">Lowest Risk</option>
          </select>
        </div>
      </div>

      {/* Cases Table */}
      <div className="card">
        {cases.length === 0 ? (
          <div className="p-12 text-center">
            <FileText className="w-12 h-12 text-slate-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-slate-900 dark:text-slate-100">No cases found</h3>
            <p className="text-slate-500 dark:text-slate-400 mt-1">
              {search || statusFilter || riskFilter
                ? 'Try adjusting your filters'
                : 'Create your first investigation case'}
            </p>
            {!search && !statusFilter && !riskFilter && (
              <Link to="/cases/new" className="btn-primary mt-4 inline-flex">
                <Plus className="w-4 h-4 mr-2" />
                Create Case
              </Link>
            )}
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="table">
                <thead>
                  <tr>
                    <th>Case Number</th>
                    <th>Title</th>
                    <th>Status</th>
                    <th>Risk</th>
                    <th>Assignee</th>
                    <th>Evidence</th>
                    <th>Updated</th>
                    <th className="text-right">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {cases.map((c) => (
                    <tr key={c.id}>
                      <td className="font-mono font-medium text-slate-900 dark:text-slate-100">
                        <Link to={`/cases/${c.id}`} className="hover:underline">
                          {c.case_number}
                        </Link>
                      </td>
                      <td className="max-w-xs truncate">
                        <Link to={`/cases/${c.id}`} className="hover:underline font-medium text-slate-900 dark:text-slate-100">
                          {c.title || 'Untitled'}
                        </Link>
                      </td>
                      <td>
                        <span className={clsx(
                          'badge',
                          c.status === 'open' && 'badge-info',
                          c.status === 'triage' && 'badge-medium',
                          c.status === 'investigating' && 'badge-medium',
                          c.status === 'closed' && 'badge-low',
                          c.status === 'false_positive' && 'badge-info',
                        )}>
                          {c.status.replace('_', ' ')}
                        </span>
                      </td>
                      <td>
                        {c.risk_level && (
                          <span className={clsx(
                            'badge',
                            c.risk_level === 'critical' && 'badge-critical',
                            c.risk_level === 'high' && 'badge-high',
                            c.risk_level === 'medium' && 'badge-medium',
                            c.risk_level === 'low' && 'badge-low',
                            c.risk_level === 'informational' && 'badge-info',
                          )}>
                            {c.risk_score !== null ? `${c.risk_level} (${c.risk_score})` : c.risk_level}
                          </span>
                        )}
                      </td>
                      <td className="text-sm text-slate-500 dark:text-slate-400">
                        {c.assignee_name || '—'}
                      </td>
                      <td className="text-sm text-slate-500 dark:text-slate-400">
                        {c.evidence_count} items
                      </td>
                      <td className="text-sm text-slate-500 dark:text-slate-400">
                        {formatDistanceToNow(new Date(c.updated_at), { addSuffix: true })}
                      </td>
                      <td className="text-right">
                        <div className="flex items-center justify-end gap-1">
                          <Link
                            to={`/cases/${c.id}`}
                            className="p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-400"
                            title="View"
                          >
                            <Eye className="w-4 h-4" />
                          </Link>
                          <Link
                            to={`/cases/${c.id}/edit`}
                            className="p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-400"
                            title="Edit"
                          >
                            <Edit className="w-4 h-4" />
                          </Link>
                          <button
                            onClick={() => {
                              if (confirm(`Delete case ${c.case_number}? This cannot be undone.`)) {
                                deleteMutation.mutate(c.id);
                              }
                            }}
                            disabled={deleteMutation.isPending}
                            className="p-2 rounded-lg hover:bg-red-50 dark:hover:bg-red-900/30 text-red-600 dark:text-red-400"
                            title="Delete"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Pagination */}
            {pagination && pagination.total_pages > 1 && (
              <div className="p-4 border-t border-slate-200 dark:border-slate-700 flex items-center justify-between">
                <p className="text-sm text-slate-500 dark:text-slate-400">
                  Showing {(page - 1) * PAGE_SIZE + 1} to {Math.min(page * PAGE_SIZE, pagination.total_items)} of {pagination.total_items}
                </p>
                <div className="flex gap-2">
                  <button
                    onClick={() => setPage(page - 1)}
                    disabled={!pagination.has_prev}
                    className="btn-secondary text-sm"
                  >
                    <ChevronDown className="w-4 h-4" />
                    Previous
                  </button>
                  <button
                    onClick={() => setPage(page + 1)}
                    disabled={!pagination.has_next}
                    className="btn-secondary text-sm"
                  >
                    Next
                    <ChevronDown className="w-4 h-4" />
                  </button>
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}

export default CasesPage;