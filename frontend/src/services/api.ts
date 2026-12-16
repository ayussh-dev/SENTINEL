import axios, { AxiosError, type AxiosInstance, type InternalAxiosRequestConfig } from 'axios';
import { useAuthStore } from '../store/authStore';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';
const WS_BASE_URL = import.meta.env.VITE_WS_BASE_URL || 'ws://localhost:8000/ws';

class ApiClient {
  private client: AxiosInstance;
  private refreshTokenPromise: Promise<string> | null = null;

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      timeout: 30000,
      headers: {
        'Content-Type': 'application/json',
      },
      withCredentials: true,
    });

    this.setupInterceptors();
  }

  private setupInterceptors() {
    // Request interceptor - add auth token
    this.client.interceptors.request.use(
      (config: InternalAxiosRequestConfig) => {
        const accessToken = useAuthStore.getState().accessToken;
        if (accessToken && config.headers) {
          config.headers.Authorization = `Bearer ${accessToken}`;
        }
        return config;
      },
      (error) => Promise.reject(error)
    );

    // Response interceptor - handle token refresh
    this.client.interceptors.response.use(
      (response) => response,
      async (error: AxiosError) => {
        const originalRequest = error.config as InternalAxiosRequestConfig & { _retry?: boolean };

        if (error.response?.status === 401 && !originalRequest._retry) {
          originalRequest._retry = true;

          try {
            const newAccessToken = await this.refreshAccessToken();
            if (originalRequest.headers) {
              originalRequest.headers.Authorization = `Bearer ${newAccessToken}`;
            }
            return this.client(originalRequest);
          } catch (refreshError) {
            // Refresh failed - logout
            useAuthStore.getState().logout();
            window.location.href = '/login';
            return Promise.reject(refreshError);
          }
        }

        return Promise.reject(error);
      }
    );
  }

  private async refreshAccessToken(): Promise<string> {
    if (this.refreshTokenPromise) {
      return this.refreshTokenPromise;
    }

    this.refreshTokenPromise = (async () => {
      const refreshToken = useAuthStore.getState().refreshToken;
      if (!refreshToken) {
        throw new Error('No refresh token');
      }

      const response = await axios.post(
        `${API_BASE_URL}/auth/refresh`,
        { refresh_token: refreshToken },
        { withCredentials: true }
      );

      const { access_token, refresh_token } = response.data;
      useAuthStore.getState().setTokens(access_token, refresh_token);
      return access_token;
    })();

    try {
      return await this.refreshTokenPromise;
    } finally {
      this.refreshTokenPromise = null;
    }
  }

  // Auth endpoints
  async login(email: string, password: string, rememberMe = false) {
    const response = await this.client.post('/auth/login', { email, password, remember_me: rememberMe });
    return response.data;
  }

  async register(data: { email: string; password: string; full_name: string; role?: string }) {
    const response = await this.client.post('/auth/register', data);
    return response.data;
  }

  async refresh(refreshToken: string) {
    const response = await this.client.post('/auth/refresh', { refresh_token: refreshToken });
    return response.data;
  }

  async logout() {
    const response = await this.client.post('/auth/logout');
    return response.data;
  }

  async getMe() {
    const response = await this.client.get('/auth/me');
    return response.data;
  }

  // Analysis endpoints
  async analyzeUrl(data: { url: string; options?: any; metadata?: any }) {
    const response = await this.client.post('/analyze/url', data);
    return response.data;
  }

  async analyzeMessage(data: { content: string; content_type: string; headers?: any; options?: any; metadata?: any }) {
    const response = await this.client.post('/analyze/message', data);
    return response.data;
  }

  async analyzeTransaction(data: { transactions: any[]; account_profile: any; options?: any; metadata?: any }) {
    const response = await this.client.post('/analyze/transaction', data);
    return response.data;
  }

  async getAnalysisStatus(submissionId: string) {
    const response = await this.client.get(`/analyze/status/${submissionId}`);
    return response.data;
  }

  // Case endpoints
  async createCase(data: { title: string; description?: string; evidence_ids?: string[]; tags?: string[]; priority?: number; assignee_id?: string }) {
    const response = await this.client.post('/cases', data);
    return response.data;
  }

  async getCases(params?: { page?: number; page_size?: number; sort?: string; filter?: any }) {
    const response = await this.client.get('/cases', { params });
    return response.data;
  }

  async getCase(caseId: string) {
    const response = await this.client.get(`/cases/${caseId}`);
    return response.data;
  }

  async updateCase(caseId: string, data: Partial<{ title: string; description: string; status: string; risk_level: string; risk_score: number; tags: string[]; priority: number; assignee_id: string }>) {
    const response = await this.client.patch(`/cases/${caseId}`, data);
    return response.data;
  }

  async deleteCase(caseId: string) {
    const response = await this.client.delete(`/cases/${caseId}`);
    return response.data;
  }

  async getCaseGraph(caseId: string, params?: { depth?: number; node_types?: string; relationship_types?: string; limit?: number }) {
    const response = await this.client.get(`/cases/${caseId}/graph`, { params });
    return response.data;
  }

  async addCaseEvidence(caseId: string, data: { evidence_type: string; raw_content: any; source?: string; provenance?: any }) {
    const response = await this.client.post(`/cases/${caseId}/evidence`, data);
    return response.data;
  }

  async getCaseEvidence(caseId: string) {
    const response = await this.client.get(`/cases/${caseId}/evidence`);
    return response.data;
  }

  async addCaseNote(caseId: string, data: { content: string; note_type?: string; metadata?: any }) {
    const response = await this.client.post(`/cases/${caseId}/notes`, data);
    return response.data;
  }

  async getCaseNotes(caseId: string) {
    const response = await this.client.get(`/cases/${caseId}/notes`);
    return response.data;
  }

  async generateCaseReport(caseId: string, data: { format: 'pdf' | 'json'; title?: string; sections?: string[]; include_raw_evidence?: boolean; include_model_details?: boolean }) {
    const response = await this.client.post(`/cases/${caseId}/report`, data, {
      responseType: data.format === 'pdf' ? 'blob' : 'json',
    });
    return response.data;
  }

  async getCaseTimeline(caseId: string) {
    const response = await this.client.get(`/cases/${caseId}/timeline`);
    return response.data;
  }

  // Graph endpoints
  async getGraphNode(nodeId: string) {
    const response = await this.client.get(`/graph/nodes/${nodeId}`);
    return response.data;
  }

  async getGraphNeighbors(nodeId: string, params?: { depth?: number; relationship_types?: string; node_types?: string; limit?: number }) {
    const response = await this.client.get(`/graph/nodes/${nodeId}/neighbors`, { params });
    return response.data;
  }

  async searchGraph(data: { query: string; node_types?: string[]; limit?: number; fuzzy?: boolean }) {
    const response = await this.client.post('/graph/search', data);
    return response.data;
  }

  async findGraphPath(data: { source: string; target: string; max_depth?: number; relationship_types?: string[]; algorithm?: 'shortest' | 'all' }) {
    const response = await this.client.post('/graph/path', data);
    return response.data;
  }

  async getGraphClusters(params?: { algorithm?: string; min_size?: number; min_risk_score?: number; limit?: number }) {
    const response = await this.client.get('/graph/clusters', { params });
    return response.data;
  }

  // Threat Intelligence endpoints
  async getThreatIndicators(params?: { indicator_type?: string; source?: string; is_active?: boolean; tags?: string; malware_families?: string; threat_actors?: string; page?: number; page_size?: number }) {
    const response = await this.client.get('/threat-intel/indicators', { params });
    return response.data;
  }

  async createThreatIndicator(data: any) {
    const response = await this.client.post('/threat-intel/indicators', data);
    return response.data;
  }

  async getThreatIndicator(indicatorId: string) {
    const response = await this.client.get(`/threat-intel/indicators/${indicatorId}`);
    return response.data;
  }

  async createThreatFeed(data: any) {
    const response = await this.client.post('/threat-intel/feeds', data);
    return response.data;
  }

  async getThreatFeeds(isEnabled?: boolean) {
    const response = await this.client.get('/threat-intel/feeds', { params: { is_enabled: isEnabled } });
    return response.data;
  }

  async ingestStix(bundle: any, source: string = 'stix_feed') {
    const response = await this.client.post('/threat-intel/ingest/stix', { bundle, source });
    return response.data;
  }

  async ingestTaxii(collectionId: string, limit: number = 1000) {
    const response = await this.client.post('/threat-intel/ingest/taxii', { collection_id: collectionId, limit });
    return response.data;
  }

  // Model endpoints
  async getModels() {
    const response = await this.client.get('/models');
    return response.data;
  }

  async getModelVersions(moduleName: string) {
    const response = await this.client.get(`/models/${moduleName}/versions`);
    return response.data;
  }

  async promoteModel(moduleName: string, version: string, data: { stage: string; config?: any }) {
    const response = await this.client.post(`/models/${moduleName}/versions/${version}/promote`, data);
    return response.data;
  }

  async getModelMetrics(moduleName: string, version: string, days: number = 7) {
    const response = await this.client.get('/models/metrics', { params: { module_name: moduleName, version, days } });
    return response.data;
  }

  async getDriftReports(moduleName?: string, version?: string, days: number = 30) {
    const response = await this.client.get('/models/drift', { params: { module_name: moduleName, version, days } });
    return response.data;
  }

  // System endpoints
  async getHealth() {
    const response = await this.client.get('/system/health');
    return response.data;
  }

  async getSystemMetrics() {
    const response = await this.client.get('/system/metrics');
    return response.data;
  }

  async getVersion() {
    const response = await this.client.get('/system/version');
    return response.data;
  }

  // Admin endpoints
  async getUsers(params?: { page?: number; page_size?: number; role?: string; is_active?: boolean }) {
    const response = await this.client.get('/admin/users', { params });
    return response.data;
  }

  async createUser(data: { email: string; password: string; full_name: string; role: string }) {
    const response = await this.client.post('/admin/users', data);
    return response.data;
  }

  async getUser(userId: string) {
    const response = await this.client.get(`/admin/users/${userId}`);
    return response.data;
  }

  async updateUser(userId: string, data: { full_name?: string; role?: string; is_active?: boolean }) {
    const response = await this.client.patch(`/admin/users/${userId}`, data);
    return response.data;
  }

  async deleteUser(userId: string) {
    const response = await this.client.delete(`/admin/users/${userId}`);
    return response.data;
  }

  async getAuditLogs(params?: { page?: number; page_size?: number; user_id?: string; action?: string; resource_type?: string; resource_id?: string }) {
    const response = await this.client.get('/admin/audit-logs', { params });
    return response.data;
  }

  async getSystemConfig() {
    const response = await this.client.get('/admin/config');
    return response.data;
  }

  async getConfigValue(key: string) {
    const response = await this.client.get(`/admin/config/${key}`);
    return response.data;
  }

  async updateConfigValue(key: string, value: any) {
    const response = await this.client.patch(`/admin/config/${key}`, { value });
    return response.data;
  }

  // WebSocket connections
  createAnalysisWebSocket(submissionId: string, token: string): WebSocket {
    const ws = new WebSocket(`${WS_BASE_URL}/analysis/${submissionId}?token=${token}`);
    return ws;
  }

  createCaseWebSocket(caseId: string, token: string): WebSocket {
    const ws = new WebSocket(`${WS_BASE_URL}/cases/${caseId}?token=${token}`);
    return ws;
  }

  createNotificationsWebSocket(token: string): WebSocket {
    const ws = new WebSocket(`${WS_BASE_URL}/notifications?token=${token}`);
    return ws;
  }
}

export const api = new ApiClient();
export default api;