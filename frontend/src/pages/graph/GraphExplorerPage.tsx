import { useState, useEffect } from 'react';
import { useQuery } from '@tanstack/react-query';
import { api } from '../../services/api';
import { clsx } from 'clsx';
import {
  Search,
  ZoomIn,
  ZoomOut,
  RotateCcw,
  Target,
  Share2,
  Download,
  Filter,
  Link,
  X,
} from 'lucide-react';
import { LoadingSpinner } from '../../components/ui/LoadingSpinner';
import { toast } from 'react-hot-toast';

interface GraphNode {
  id: string;
  type: string;
  label: string;
  properties: Record<string, any>;
  cases: string[];
}

interface GraphEdge {
  id: string;
  type: string;
  source: string;
  target: string;
  properties: Record<string, any>;
}

interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
  stats: {
    node_count: number;
    relationship_count: number;
    max_depth: number;
  };
}

interface GraphSearchResult {
  id: string;
  type: string;
  label: string;
  score: number;
  properties: Record<string, any>;
}

interface GraphCluster {
  cluster_id: number;
  size: number;
  avg_risk_score: number;
  entity_types: Record<string, number>;
  top_indicators: string[];
  cases: string[];
  representative_entities: string[];
}

export function GraphExplorerPage() {
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [viewMode, setViewMode] = useState<'graph' | 'table'>('graph');
  const [filters, setFilters] = useState({
    nodeTypes: [] as string[],
    relationshipTypes: [] as string[],
    minRiskScore: 0,
    maxDepth: 2,
  });
  const [graphData] = useState<GraphData | null>(null);
  const [isLoadingGraph, setIsLoadingGraph] = useState(false);

  // Search results
  const { data: searchResults, isLoading: searchLoading } = useQuery({
    queryKey: ['graph-search', searchQuery],
    queryFn: () => api.searchGraph({ query: searchQuery, limit: 20, fuzzy: true }),
    enabled: searchQuery.length >= 2,
  });

  // Clusters
  const { data: clusters } = useQuery({
    queryKey: ['graph-clusters'],
    queryFn: () => api.getGraphClusters({ min_size: 3, limit: 50 }),
  });

  // Load initial graph (could be clusters overview or recent)
  useEffect(() => {
    loadGraphOverview();
  }, []);

  const loadGraphOverview = async () => {
    setIsLoadingGraph(true);
    try {
      // Load first cluster or default view
      if (clusters?.data?.length > 0) {
        await api.getGraphClusters({
          min_size: 3,
          limit: 1
        });
      }
    } catch (error) {
      console.error('Failed to load graph overview:', error);
    } finally {
      setIsLoadingGraph(false);
    }
  };

  const handleSearch = (query: string) => {
    setSearchQuery(query);
  };

  const handleSearchResultClick = (result: GraphSearchResult) => {
    // Navigate to node or load its neighborhood
    console.log('Navigate to:', result);
  };

  const handleFilterChange = (key: string, value: any) => {
    setFilters(prev => ({ ...prev, [key]: value }));
  };

  const exportGraph = async () => {
    if (!graphData) return;
    const dataStr = JSON.stringify(graphData, null, 2);
    const blob = new Blob([dataStr], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `graph-export-${Date.now()}.json`;
    a.click();
    URL.revokeObjectURL(url);
    toast.success('Graph exported');
  };

  return (
    <div className="space-y-6 animate-in">
      {/* Header */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100">Graph Explorer</h1>
          <p className="text-slate-500 dark:text-slate-400 mt-1">
            Explore entity relationships and threat clusters
          </p>
        </div>
        <div className="flex items-center gap-3">
          <div className="hidden sm:block">
            <button onClick={() => setViewMode('graph')} className={clsx('px-3 py-2 rounded-lg text-sm', viewMode === 'graph' ? 'bg-sentinel-100 text-sentinel-700 dark:bg-sentinel-900/30 dark:text-sentinel-300' : 'text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800')}>
              Graph
            </button>
            <button onClick={() => setViewMode('table')} className={clsx('px-3 py-2 rounded-lg text-sm', viewMode === 'table' ? 'bg-sentinel-100 text-sentinel-700 dark:bg-sentinel-900/30 dark:text-sentinel-300' : 'text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800')}>
              Table
            </button>
          </div>
          <button onClick={exportGraph} className="btn-secondary">
            <Download className="w-4 h-4 mr-2" />
            Export
          </button>
        </div>
      </div>

      {/* Search & Filters */}
      <div className="card p-4">
        <div className="flex flex-col lg:flex-row gap-4">
          <div className="relative flex-1 max-w-xl">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
            <input
              type="text"
              placeholder="Search: domain, IP, URL, email, hash..."
              value={searchQuery}
              onChange={(e) => handleSearch(e.target.value)}
              className="input pl-10"
            />
          </div>

          <div className="flex flex-wrap gap-2">
            <div className="relative">
              <Filter className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
              <select
                value={filters.nodeTypes.join(',')}
                onChange={(e) => handleFilterChange('nodeTypes', e.target.value.split(','))}
                className="input pl-10 max-w-xs"
                multiple
              >
                <option value="Email">Email</option>
                <option value="URL">URL</option>
                <option value="Domain">Domain</option>
                <option value="IPAddress">IP Address</option>
                <option value="FileHash">File Hash</option>
                <option value="Account">Account</option>
                <option value="Transaction">Transaction</option>
                <option value="Indicator">Indicator</option>
              </select>
            </div>

            <div className="relative">
              <select
                value={filters.minRiskScore}
                onChange={(e) => handleFilterChange('minRiskScore', parseInt(e.target.value))}
                className="input max-w-xs"
              >
                <option value="0">Min Risk: 0</option>
                <option value="20">Min Risk: 20</option>
                <option value="40">Min Risk: 40</option>
                <option value="60">Min Risk: 60</option>
                <option value="80">Min Risk: 80</option>
              </select>
            </div>

            <div className="relative">
              <select
                value={filters.maxDepth}
                onChange={(e) => handleFilterChange('maxDepth', parseInt(e.target.value))}
                className="input max-w-xs"
              >
                <option value="1">Depth: 1</option>
                <option value="2">Depth: 2</option>
                <option value="3">Depth: 3</option>
                <option value="4">Depth: 4</option>
              </select>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="grid lg:grid-cols-4 gap-6">
        {/* Sidebar - Search Results & Filters */}
        <div className="lg:col-span-1 space-y-6">
          {/* Search Results */}
          <div className="card">
            <div className="card-header flex items-center justify-between">
              <h2 className="text-lg font-semibold">Search Results</h2>
              {searchResults?.data?.length && (
                <span className="text-sm text-slate-500 dark:text-slate-400">
                  {searchResults.data.length} results
                </span>
              )}
            </div>
            <div className="card-body">
              {searchLoading ? (
                <LoadingSpinner />
              ) : searchResults?.data?.length > 0 ? (
                <div className="space-y-2 max-h-64 overflow-y-auto">
                  {searchResults.data.map((result: GraphSearchResult) => (
                    <button
                      key={result.id}
                      onClick={() => handleSearchResultClick(result)}
                      className="w-full text-left p-3 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 flex items-center gap-3 text-left"
                    >
                      <div className="w-8 h-8 rounded-lg bg-sentinel-100 dark:bg-sentinel-900/30 flex items-center justify-center flex-shrink-0">
                        {result.type === 'Domain' && <svg className="w-5 h-5 text-sentinel-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 12a9 9 0 01-9 9H3" /><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 3a6 6 0 100 12" /></svg>}
                        {result.type === 'IPAddress' && <svg className="w-5 h-5 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M18.364 5.636l-3.536 3.536m0 5.656l3.536 3.536M9.172 9.172L5.636 5.636m0 5.656l3.536 3.536M21 12a9 9 0 11-18 0 9 9 0 0118 0zm-5 0a4 4 0 11-8 0 4 4 0 018 0z" /></svg>}
                        {result.type === 'URL' && <svg className="w-5 h-5 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 11-5.656-5.656l3-3a4 4 0 015.656 0l4 4a4 4 0 010 5.656l-4 4a4 4 0 01-5.656 0l-4-4a4 4 0 010-5.656l4-4z" /></svg>}
                        {result.type === 'Email' && <svg className="w-5 h-5 text-purple-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" /></svg>}
                        {result.type === 'FileHash' && <svg className="w-5 h-5 text-orange-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H7a2 2 0 00-2 2v10a2 2 0 002 2z" /></svg>}
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="font-medium text-sm text-slate-900 dark:text-slate-100 truncate">{result.label}</p>
                        <p className="text-xs text-slate-500 dark:text-slate-400">{result.type}</p>
                      </div>
                      <span className="text-xs text-slate-400">{Math.round(result.score * 100)}%</span>
                  </button>
                ))}
                </div>
              ) : searchQuery.length >= 2 ? (
                <p className="text-slate-500 dark:text-slate-400 text-sm py-4">No results found</p>
              ) : (
                <p className="text-slate-400 dark:text-slate-500 text-sm py-4">Enter 2+ characters to search</p>
              )}
            </div>
          </div>

          {/* Clusters */}
          {clusters?.data?.length > 0 && (
            <div className="card">
              <div className="card-header">
                <h2 className="text-lg font-semibold">Threat Clusters</h2>
              </div>
              <div className="card-body">
                <div className="space-y-3">
                  {clusters.data.slice(0, 5).map((cluster: GraphCluster) => (
                    <button
                      key={cluster.cluster_id}
                      className="w-full text-left p-3 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 flex items-center justify-between"
                    >
                      <div>
                        <p className="font-medium text-sm text-slate-900 dark:text-slate-100">
                          Cluster #{cluster.cluster_id}
                        </p>
                        <p className="text-xs text-slate-500 dark:text-slate-400">
                          {cluster.size} entities • {cluster.cases.length} cases
                        </p>
                      </div>
                      <span className={clsx(
                        'badge',
                        cluster.avg_risk_score >= 80 && 'badge-critical',
                        cluster.avg_risk_score >= 60 && 'badge-high',
                        cluster.avg_risk_score >= 40 && 'badge-medium',
                        cluster.avg_risk_score < 40 && 'badge-low',
                      )}>
                        {cluster.avg_risk_score.toFixed(1)}
                      </span>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Main Graph View */}
        <div className="lg:col-span-3 space-y-6">
          {/* Selected Node Details */}
          {selectedNode && (
            <div className="card animate-in">
              <div className="card-header flex items-center justify-between">
                <h2 className="text-lg font-semibold">Node Details</h2>
                <button onClick={() => setSelectedNode(null)} className="p-1 text-slate-400 hover:text-slate-600">
                  <X className="w-5 h-5" />
                </button>
              </div>
              <div className="card-body">
                <div className="flex items-center gap-3 mb-4">
                  <div className="w-12 h-12 rounded-lg bg-sentinel-100 dark:bg-sentinel-900/30 flex items-center justify-center">
                    {selectedNode.type === 'Domain' && <svg className="w-6 h-6 text-sentinel-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 12a9 9 0 01-9 9H3" /><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 3a6 6 0 100 12" /></svg>}
                    {selectedNode.type === 'IPAddress' && <svg className="w-6 h-6 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M18.364 5.636l-3.536 3.536m0 5.656l3.536 3.536M9.172 9.172L5.636 5.636m0 5.656l3.536 3.536M21 12a9 9 0 11-18 0 9 9 0 0118 0zm-5 0a4 4 0 11-8 0 4 4 0 018 0z" /></svg>}
                    {selectedNode.type === 'URL' && <svg className="w-6 h-6 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 11-5.656-5.656l3-3a4 4 0 015.656 0l4 4a4 4 0 010 5.656l-4 4a4 4 0 01-5.656 0l-4-4a4 4 0 010-5.656l4-4z" /></svg>}
                    {selectedNode.type === 'Email' && <svg className="w-6 h-6 text-purple-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" /></svg>}
                  </div>
                  <div>
                    <h3 className="font-semibold text-slate-900 dark:text-slate-100">{selectedNode.label}</h3>
                    <span className={clsx(
                      'badge',
                      selectedNode.properties.risk_score >= 80 && 'badge-critical',
                      selectedNode.properties.risk_score >= 60 && 'badge-high',
                      selectedNode.properties.risk_score >= 40 && 'badge-medium',
                      selectedNode.properties.risk_score < 40 && 'badge-low',
                    )}>
                      Risk: {selectedNode.properties.risk_score || 'N/A'}
                    </span>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <h4 className="font-medium text-slate-700 dark:text-slate-300 mb-2">Properties</h4>
                    <dl className="space-y-2 text-sm">
                      {Object.entries(selectedNode.properties).map(([key, value]) => (
                        <div key={key} className="flex justify-between">
                          <dt className="text-slate-500 dark:text-slate-400 capitalize">{key.replace(/_/g, ' ')}</dt>
                          <dd className="font-medium text-slate-900 dark:text-slate-100">{String(value)}</dd>
                        </div>
                      ))}
                    </dl>
                  </div>
                  <div>
                    <h4 className="font-medium text-slate-700 dark:text-slate-300 mb-2">Associated Cases</h4>
                    <div className="flex flex-wrap gap-2">
                      {selectedNode.cases.map((caseNum: string) => (
                        <Link key={caseNum} to={`/cases/${caseNum}`} className="badge-info">
                          {caseNum}
                        </Link>
                      ))}
                    </div>
                  </div>
                </div>

                <div className="flex gap-2 mt-4">
                  <button className="btn-secondary">
                    <Target className="w-4 h-4 mr-2" />
                    Focus in Graph
                  </button>
                  <button className="btn-secondary">
                    <Share2 className="w-4 h-4 mr-2" />
                    Share Node
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* Graph Visualization Area */}
          <div className="card h-[600px]">
            <div className="card-header flex items-center justify-between">
              <h2 className="text-lg font-semibold">Graph Visualization</h2>
              <div className="flex items-center gap-2">
                <button className="p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800" title="Zoom In">
                  <ZoomIn className="w-5 h-5" />
                </button>
                <button className="p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800" title="Zoom Out">
                  <ZoomOut className="w-5 h-5" />
                </button>
                <button className="p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800" title="Reset View">
                  <RotateCcw className="w-5 h-5" />
                </button>
              </div>
            </div>
            <div className="card-body h-[520px] relative">
              {isLoadingGraph ? (
                <div className="h-full flex items-center justify-center">
                  <LoadingSpinner size="lg" />
                </div>
              ) : graphData ? (
                <div className="h-full flex items-center justify-center text-slate-500 dark:text-slate-400">
                  <div className="text-center">
                    <p className="font-medium">Graph Visualization</p>
                    <p className="text-sm text-slate-500 mt-1">
                      {graphData.nodes.length} nodes, {graphData.edges.length} edges
                    </p>
                    <p className="text-xs text-slate-400 mt-2">
                      React Flow / Cytoscape.js integration would render here
                    </p>
                  </div>
                </div>
              ) : (
                <div className="h-full flex items-center justify-center text-slate-500 dark:text-slate-400">
                  <div className="text-center">
                    <Target className="w-16 h-16 mx-auto mb-4 text-slate-300 dark:text-slate-600" />
                    <p className="text-lg font-medium">No graph data loaded</p>
                    <p className="text-sm text-slate-500 mt-1">
                      Search for entities or select a cluster to visualize
                    </p>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default GraphExplorerPage;