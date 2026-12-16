import { useState, useEffect } from 'react';
import { useForm, useFieldArray } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useMutation } from '@tanstack/react-query';
import { api } from '../../services/api';
import { useAuth } from '../../contexts/AuthContext';
import { LoadingSpinner } from '../../components/ui/LoadingSpinner';
import { clsx } from 'clsx';
import {
  Link2,
  Mail,
  CreditCard,
  FileText,
  Plus,
  Trash2,
  AlertTriangle,
  CheckCircle,
  Clock,
  Zap,
  Loader2,
  X,
} from 'lucide-react';
import { toast } from 'react-hot-toast';

const urlSchema = z.object({
  url: z.string().url('Invalid URL format'),
  options: z.object({
    follow_redirects: z.boolean().default(true),
    max_redirects: z.number().default(5),
    timeout_seconds: z.number().default(10),
    check_threat_intel: z.boolean().default(true),
    extract_cert: z.boolean().default(false),
  }).default({ follow_redirects: true, max_redirects: 5, timeout_seconds: 10, check_threat_intel: true, extract_cert: false }),
});

const messageSchema = z.object({
  content: z.string().min(1, 'Message content is required').max(50000, 'Content too long'),
  content_type: z.enum(['email', 'sms']).default('email'),
  headers: z.record(z.string()).default({}),
  options: z.object({
    extract_urls: z.boolean().default(true),
    analyze_urls: z.boolean().default(true),
    ner_model: z.string().default('en_core_web_sm'),
    check_threat_intel: z.boolean().default(true),
  }).default({ extract_urls: true, analyze_urls: true, ner_model: 'en_core_web_sm', check_threat_intel: true }),
});

const transactionSchema = z.object({
  transactions: z.array(z.object({
    txn_id: z.string(),
    account_id: z.string(),
    amount: z.number(),
    currency: z.string().default('USD'),
    timestamp: z.string(),
    txn_type: z.enum(['debit', 'credit', 'transfer', 'payment', 'withdrawal', 'deposit']),
    status: z.string().default('completed'),
    merchant_name: z.string().optional(),
    merchant_category: z.string().optional(),
    merchant_country: z.string().optional(),
    counterparty_account: z.string().optional(),
    counterparty_name: z.string().optional(),
    counterparty_country: z.string().optional(),
    channel: z.string().optional(),
    device_fingerprint: z.string().optional(),
    ip_address: z.string().optional(),
  })).min(1, 'At least one transaction required'),
  account_profile: z.object({
    account_id: z.string(),
    type: z.string().default('checking'),
    institution: z.string(),
    currency: z.string().default('USD'),
    kyc_status: z.string().default('verified'),
    historical_transactions: z.number().default(0),
  }),
  options: z.object({
    models: z.array(z.string()).default(['isolation_forest', 'xgboost']),
    threshold_percentile: z.number().default(95),
  }).default({ models: ['isolation_forest', 'xgboost'], threshold_percentile: 95 }),
});

type UrlFormData = z.infer<typeof urlSchema>;
type MessageFormData = z.infer<typeof messageSchema>;
type TransactionFormData = z.infer<typeof transactionSchema>;

type AnalysisType = 'url' | 'message' | 'transaction';

interface AnalysisResult {
  submission_id: string;
  status: string;
  progress: number;
  stage: string;
  message: string;
  result?: any;
  error?: string;
}

export function ThreatScannerPage() {
  const [activeTab, setActiveTab] = useState<AnalysisType>('url');
  const [analysisResult, setAnalysisResult] = useState<AnalysisResult | null>(null);
  const [isPolling, setIsPolling] = useState(false);
  const [pollInterval, setPollInterval] = useState<ReturnType<typeof setInterval> | null>(null);

  // URL Form
  const urlForm = useForm<UrlFormData>({
    resolver: zodResolver(urlSchema),
    defaultValues: {
      url: '',
      options: {
        follow_redirects: true,
        max_redirects: 5,
        timeout_seconds: 10,
        check_threat_intel: true,
        extract_cert: false,
      },
    },
  });

  // Message Form
  const messageForm = useForm<MessageFormData>({
    resolver: zodResolver(messageSchema),
    defaultValues: {
      content: '',
      content_type: 'email',
      headers: {},
      options: {
        extract_urls: true,
        analyze_urls: true,
        ner_model: 'en_core_web_sm',
        check_threat_intel: true,
      },
    },
  });

  // Transaction Form
  const transactionForm = useForm<TransactionFormData>({
    resolver: zodResolver(transactionSchema),
    defaultValues: {
      transactions: [{
        txn_id: '',
        account_id: '',
        amount: 0,
        currency: 'USD',
        timestamp: new Date().toISOString(),
        txn_type: 'debit',
        status: 'completed',
      }],
      account_profile: {
        account_id: '',
        type: 'checking',
        institution: '',
        currency: 'USD',
        kyc_status: 'verified',
        historical_transactions: 0,
      },
      options: {
        models: ['isolation_forest', 'xgboost'],
        threshold_percentile: 95,
      },
    },
  });

  const { fields: transactions, append: addTransaction, remove: removeTransaction } = useFieldArray({
    control: transactionForm.control,
    name: 'transactions',
  });

  // Analysis mutation
  const analysisMutation = useMutation({
    mutationFn: async (data: { type: AnalysisType; payload: any }) => {
      switch (data.type) {
        case 'url':
          return api.analyzeUrl(data.payload);
        case 'message':
          return api.analyzeMessage(data.payload);
        case 'transaction':
          return api.analyzeTransaction(data.payload);
      }
    },
    onSuccess: (response) => {
      const submissionId = response.data.submission_id;
      setAnalysisResult({ submission_id: submissionId, status: 'pending', progress: 0, stage: 'queued', message: 'Analysis queued' });
      startPolling(submissionId);
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.error?.message || 'Analysis failed');
    },
  });

  const startPolling = (submissionId: string) => {
    setIsPolling(true);
    const interval = setInterval(async () => {
      try {
        const response = await api.getAnalysisStatus(submissionId);
        const status = response.data;
        setAnalysisResult(prev => prev ? { ...prev, ...status } : status);

        if (status.status === 'completed' || status.status === 'failed') {
          stopPolling();
          if (status.status === 'completed') {
            toast.success('Analysis completed');
          } else {
            toast.error(status.error || 'Analysis failed');
          }
        }
      } catch (error) {
        console.error('Polling error:', error);
      }
    }, 2000);
    setPollInterval(interval);
  };

  const stopPolling = () => {
    if (pollInterval) {
      clearInterval(pollInterval);
      setPollInterval(null);
    }
    setIsPolling(false);
  };

  // Cleanup on unmount
  useEffect(() => {
    return () => stopPolling();
  }, []);

  const handleUrlSubmit = (data: UrlFormData) => {
    analysisMutation.mutate({ type: 'url', payload: data });
  };

  const handleMessageSubmit = (data: MessageFormData) => {
    analysisMutation.mutate({ type: 'message', payload: data });
  };

  const handleTransactionSubmit = (data: TransactionFormData) => {
    analysisMutation.mutate({ type: 'transaction', payload: data });
  };

  const getTabIcon = (tab: AnalysisType) => {
    switch (tab) {
      case 'url': return <Link2 className="w-5 h-5" />;
      case 'message': return <Mail className="w-5 h-5" />;
      case 'transaction': return <CreditCard className="w-5 h-5" />;
    }
  };

  const getTabLabel = (tab: AnalysisType) => {
    switch (tab) {
      case 'url': return 'URL';
      case 'message': return 'Message';
      case 'transaction': return 'Transaction';
    }
  };

  return (
    <div className="space-y-6 animate-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100">Threat Scanner</h1>
          <p className="text-slate-500 dark:text-slate-400 mt-1">
            Analyze URLs, messages, and transactions for threats
          </p>
        </div>
      </div>

      {/* Tab Navigation */}
      <div className="card">
        <div className="border-b border-slate-200 dark:border-slate-700">
          <nav className="flex gap-1 px-4" aria-label="Analysis type">
            {(['url', 'message', 'transaction'] as AnalysisType[]).map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={clsx(
                  'px-6 py-4 text-sm font-medium transition-colors border-b-2 -mb-px',
                  activeTab === tab
                    ? 'text-sentinel-600 dark:text-sentinel-400 border-sentinel-500'
                    : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-300 border-transparent'
                )}
              >
                <span className="flex items-center gap-2">
                  {getTabIcon(tab)}
                  {getTabLabel(tab)}
                </span>
              </button>
            ))}
          </nav>
        </div>

        <div className="p-6">
          {/* URL Tab */}
          {activeTab === 'url' && (
            <form onSubmit={urlForm.handleSubmit(handleUrlSubmit)} className="space-y-6">
              <div>
                <label htmlFor="url" className="label">URL to Analyze</label>
                <div className="relative">
                  <Link2 className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                  <input
                    {...urlForm.register('url')}
                    type="url"
                    id="url"
                    className="input pl-10"
                    placeholder="https://example.com/suspicious-page"
                    disabled={analysisMutation.isPending}
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="label">Max Redirects</label>
                  <input
                    {...urlForm.register('options.max_redirects', { valueAsNumber: true })}
                    type="number"
                    min={0}
                    max={20}
                    className="input"
                  />
                </div>
                <div>
                  <label className="label">Timeout (seconds)</label>
                  <input
                    {...urlForm.register('options.timeout_seconds', { valueAsNumber: true })}
                    type="number"
                    min={1}
                    max={60}
                    className="input"
                  />
                </div>
              </div>

              <div className="flex flex-wrap gap-4">
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    {...urlForm.register('options.follow_redirects')}
                    type="checkbox"
                    className="w-4 h-4 rounded border-slate-300 text-sentinel-600 focus:ring-sentinel-500"
                  />
                  <span className="text-sm text-slate-700 dark:text-slate-300">Follow redirects</span>
                </label>
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    {...urlForm.register('options.check_threat_intel')}
                    type="checkbox"
                    className="w-4 h-4 rounded border-slate-300 text-sentinel-600 focus:ring-sentinel-500"
                    defaultChecked
                  />
                  <span className="text-sm text-slate-700 dark:text-slate-300">Check threat intelligence</span>
                </label>
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    {...urlForm.register('options.extract_cert')}
                    type="checkbox"
                    className="w-4 h-4 rounded border-slate-300 text-sentinel-600 focus:ring-sentinel-500"
                  />
                  <span className="text-sm text-slate-700 dark:text-slate-300">Extract SSL certificate</span>
                </label>
              </div>

              <button
                type="submit"
                className="btn-primary w-full md:w-auto py-3"
                disabled={analysisMutation.isPending}
              >
                {analysisMutation.isPending ? (
                  <>
                    <LoadingSpinner size="sm" />
                    Analyzing...
                  </>
                ) : (
                  <>
                    <Zap className="w-4 h-4 mr-2" />
                    Analyze URL
                  </>
                )}
              </button>
            </form>
          )}

          {/* Message Tab */}
          {activeTab === 'message' && (
            <form onSubmit={messageForm.handleSubmit(handleMessageSubmit)} className="space-y-6">
              <div>
                <label className="label">Content Type</label>
                <div className="flex gap-4">
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input
                      {...messageForm.register('content_type')}
                      type="radio"
                      value="email"
                      className="w-4 h-4 text-sentinel-600 border-slate-300 focus:ring-sentinel-500"
                    />
                    <span className="text-sm">Email</span>
                  </label>
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input
                      {...messageForm.register('content_type')}
                      type="radio"
                      value="sms"
                      className="w-4 h-4 text-sentinel-600 border-slate-300 focus:ring-sentinel-500"
                    />
                    <span className="text-sm">SMS</span>
                  </label>
                </div>
              </div>

              <div>
                <label htmlFor="content" className="label">
                  Message Content <span className="text-xs text-slate-400">(max 50,000 chars)</span>
                </label>
                <textarea
                  {...messageForm.register('content')}
                  id="content"
                  rows={12}
                  className="input font-mono text-sm"
                  placeholder={messageForm.watch('content_type') === 'email'
                    ? 'From: sender@example.com\nTo: victim@company.com\nSubject: Urgent: Account Security Alert\n\nDear Customer,\nYour account has been compromised. Click here to verify: http://fake-bank.com/verify\n\nRegards,\nSecurity Team'
                    : 'URGENT: Your bank account has been suspended. Verify now: http://fake-bank.com/verify'}
                  disabled={analysisMutation.isPending}
                />
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="label">From (Email)</label>
                  <input
                    {...messageForm.register('headers.From')}
                    type="email"
                    className="input"
                    placeholder="security@company.com"
                  />
                </div>
                <div>
                  <label className="label">Subject (Email)</label>
                  <input
                    {...messageForm.register('headers.Subject')}
                    type="text"
                    className="input"
                    placeholder="Urgent: Account Security Alert"
                  />
                </div>
              </div>

              <div className="flex flex-wrap gap-4">
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    {...messageForm.register('options.extract_urls')}
                    type="checkbox"
                    className="w-4 h-4 rounded border-slate-300 text-sentinel-600 focus:ring-sentinel-500"
                    defaultChecked
                  />
                  <span className="text-sm text-slate-700 dark:text-slate-300">Extract URLs</span>
                </label>
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    {...messageForm.register('options.analyze_urls')}
                    type="checkbox"
                    className="w-4 h-4 rounded border-slate-300 text-sentinel-600 focus:ring-sentinel-500"
                    defaultChecked
                  />
                  <span className="text-sm text-slate-700 dark:text-slate-300">Analyze extracted URLs</span>
                </label>
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    {...messageForm.register('options.check_threat_intel')}
                    type="checkbox"
                    className="w-4 h-4 rounded border-slate-300 text-sentinel-600 focus:ring-sentinel-500"
                    defaultChecked
                  />
                  <span className="text-sm text-slate-700 dark:text-slate-300">Check threat intelligence</span>
                </label>
              </div>

              <button
                type="submit"
                className="btn-primary w-full md:w-auto py-3"
                disabled={analysisMutation.isPending}
              >
                {analysisMutation.isPending ? (
                  <>
                    <LoadingSpinner size="sm" />
                    Analyzing...
                  </>
                ) : (
                  <>
                    <Zap className="w-4 h-4 mr-2" />
                    Analyze Message
                  </>
                )}
              </button>
            </form>
          )}

          {/* Transaction Tab */}
          {activeTab === 'transaction' && (
            <form onSubmit={transactionForm.handleSubmit(handleTransactionSubmit)} className="space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="label">Account ID</label>
                  <input
                    {...transactionForm.register('account_profile.account_id')}
                    type="text"
                    className="input"
                    placeholder="acc_12345"
                  />
                </div>
                <div>
                  <label className="label">Institution</label>
                  <input
                    {...transactionForm.register('account_profile.institution')}
                    type="text"
                    className="input"
                    placeholder="Bank of Example"
                  />
                </div>
                <div>
                  <label className="label">Account Type</label>
                  <select
                    {...transactionForm.register('account_profile.type')}
                    className="input"
                  >
                    <option value="checking">Checking</option>
                    <option value="savings">Savings</option>
                    <option value="credit">Credit</option>
                    <option value="crypto">Crypto</option>
                    <option value="wallet">Wallet</option>
                  </select>
                </div>
                <div>
                  <label className="label">Currency</label>
                  <select
                    {...transactionForm.register('account_profile.currency')}
                    className="input"
                  >
                    <option value="USD">USD</option>
                    <option value="EUR">EUR</option>
                    <option value="GBP">GBP</option>
                    <option value="BTC">BTC</option>
                    <option value="ETH">ETH</option>
                  </select>
                </div>
                <div>
                  <label className="label">KYC Status</label>
                  <select
                    {...transactionForm.register('account_profile.kyc_status')}
                    className="input"
                  >
                    <option value="verified">Verified</option>
                    <option value="unverified">Unverified</option>
                    <option value="enhanced">Enhanced</option>
                  </select>
                </div>
              </div>

              <div>
                <div className="flex items-center justify-between mb-4">
                  <label className="label">Transactions</label>
                  <button
                    type="button"
                    onClick={() => addTransaction({
                      txn_id: `txn_${Date.now()}`,
                      account_id: '',
                      amount: 0,
                      currency: 'USD',
                      timestamp: new Date().toISOString(),
                      txn_type: 'debit',
                      status: 'completed',
                    })}
                    className="btn-secondary text-sm"
                  >
                    <Plus className="w-4 h-4 mr-1" />
                    Add Transaction
                  </button>
                </div>

                <div className="space-y-3 overflow-x-auto">
                  {transactions.map((txn, index) => (
                    <div key={txn.id} className="border border-slate-200 dark:border-slate-700 rounded-lg p-4">
                      <div className="flex items-center justify-between mb-3">
                        <h4 className="font-medium text-slate-900 dark:text-slate-100">Transaction #{index + 1}</h4>
                        <button
                          type="button"
                          onClick={() => removeTransaction(index)}
                          className="text-red-600 hover:text-red-800 p-1"
                        >
                          <Trash2 className="w-5 h-5" />
                        </button>
                      </div>

                      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                        <div>
                          <label className="label">Txn ID</label>
                          <input
                            {...transactionForm.register(`transactions.${index}.txn_id`)}
                            type="text"
                            className="input"
                          />
                        </div>
                        <div>
                          <label className="label">Account ID</label>
                          <input
                            {...transactionForm.register(`transactions.${index}.account_id`)}
                            type="text"
                            className="input"
                          />
                        </div>
                        <div>
                          <label className="label">Amount</label>
                          <input
                            {...transactionForm.register(`transactions.${index}.amount`, { valueAsNumber: true })}
                            type="number"
                            step="0.01"
                            min="0"
                            className="input"
                          />
                        </div>
                        <div>
                          <label className="label">Currency</label>
                          <select
                            {...transactionForm.register(`transactions.${index}.currency`)}
                            className="input"
                          >
                            <option value="USD">USD</option>
                            <option value="EUR">EUR</option>
                            <option value="GBP">GBP</option>
                          </select>
                        </div>
                        <div>
                          <label className="label">Type</label>
                          <select
                            {...transactionForm.register(`transactions.${index}.txn_type`)}
                            className="input"
                          >
                            <option value="debit">Debit</option>
                            <option value="credit">Credit</option>
                            <option value="transfer">Transfer</option>
                            <option value="payment">Payment</option>
                            <option value="withdrawal">Withdrawal</option>
                            <option value="deposit">Deposit</option>
                          </select>
                        </div>
                        <div>
                          <label className="label">Status</label>
                          <select
                            {...transactionForm.register(`transactions.${index}.status`)}
                            className="input"
                          >
                            <option value="completed">Completed</option>
                            <option value="pending">Pending</option>
                            <option value="failed">Failed</option>
                            <option value="reversed">Reversed</option>
                          </select>
                        </div>
                        <div>
                          <label className="label">Timestamp</label>
                          <input
                            {...transactionForm.register(`transactions.${index}.timestamp`)}
                            type="datetime-local"
                            className="input"
                          />
                        </div>
                        <div className="sm:col-span-2">
                          <label className="label">Merchant Name</label>
                          <input
                            {...transactionForm.register(`transactions.${index}.merchant_name`)}
                            type="text"
                            className="input"
                            placeholder="Amazon, Walmart, etc."
                          />
                        </div>
                        <div className="sm:col-span-2">
                          <label className="label">Merchant Category (MCC)</label>
                          <input
                            {...transactionForm.register(`transactions.${index}.merchant_category`)}
                            type="text"
                            className="input"
                            placeholder="5411, 5812, etc."
                          />
                        </div>
                        <div className="sm:col-span-2">
                          <label className="label">Counterparty Account</label>
                          <input
                            {...transactionForm.register(`transactions.${index}.counterparty_account`)}
                            type="text"
                            className="input"
                            placeholder="acc_99999"
                          />
                        </div>
                        <div className="sm:col-span-2">
                          <label className="label">Counterparty Name</label>
                          <input
                            {...transactionForm.register(`transactions.${index}.counterparty_name`)}
                            type="text"
                            className="input"
                            placeholder="John Doe"
                          />
                        </div>
                        <div className="sm:col-span-2">
                          <label className="label">Counterparty Country</label>
                          <input
                            {...transactionForm.register(`transactions.${index}.counterparty_country`)}
                            type="text"
                            className="input"
                            placeholder="US, NG, GB, etc."
                          />
                        </div>
                        <div>
                          <label className="label">Channel</label>
                          <select
                            {...transactionForm.register(`transactions.${index}.channel`)}
                            className="input"
                          >
                            <option value="online">Online</option>
                            <option value="pos">POS</option>
                            <option value="atm">ATM</option>
                            <option value="wire">Wire</option>
                            <option value="ach">ACH</option>
                            <option value="crypto">Crypto</option>
                          </select>
                        </div>
                        <div>
                          <label className="label">Device Fingerprint</label>
                          <input
                            {...transactionForm.register(`transactions.${index}.device_fingerprint`)}
                            type="text"
                            className="input"
                            placeholder="fp_abc123"
                          />
                        </div>
                        <div>
                          <label className="label">IP Address</label>
                          <input
                            {...transactionForm.register(`transactions.${index}.ip_address`)}
                            type="text"
                            className="input"
                            placeholder="192.0.2.1"
                          />
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="label">Models to Use</label>
                  <div className="flex flex-wrap gap-4">
                    <label className="flex items-center gap-2 cursor-pointer">
                      <input
                        {...transactionForm.register('options.models')}
                        type="checkbox"
                        value="isolation_forest"
                        className="w-4 h-4 rounded border-slate-300 text-sentinel-600 focus:ring-sentinel-500"
                        defaultChecked
                      />
                      <span className="text-sm">Isolation Forest</span>
                    </label>
                    <label className="flex items-center gap-2 cursor-pointer">
                      <input
                        {...transactionForm.register('options.models')}
                        type="checkbox"
                        value="xgboost"
                        className="w-4 h-4 rounded border-slate-300 text-sentinel-600 focus:ring-sentinel-500"
                        defaultChecked
                      />
                      <span className="text-sm">XGBoost</span>
                    </label>
                    <label className="flex items-center gap-2 cursor-pointer">
                      <input
                        {...transactionForm.register('options.models')}
                        type="checkbox"
                        value="autoencoder"
                        className="w-4 h-4 rounded border-slate-300 text-sentinel-600 focus:ring-sentinel-500"
                      />
                      <span className="text-sm">Autoencoder</span>
                    </label>
                  </div>
                </div>
                <div>
                  <label className="label">Threshold Percentile</label>
                  <input
                    {...transactionForm.register('options.threshold_percentile', { valueAsNumber: true })}
                    type="number"
                    min={50}
                    max={99}
                    className="input"
                  />
                </div>
              </div>

              <button
                type="submit"
                className="btn-primary w-full md:w-auto py-3"
                disabled={analysisMutation.isPending}
              >
                {analysisMutation.isPending ? (
                  <>
                    <LoadingSpinner size="sm" />
                    Analyzing...
                  </>
                ) : (
                  <>
                    <Zap className="w-4 h-4 mr-2" />
                    Analyze Transactions
                  </>
                )}
              </button>
            </form>
          )}
        </div>
      </div>

      {/* Results Panel */}
      {analysisResult && (
        <div className="card animate-in">
          <div className="card-header flex items-center justify-between">
            <h2 className="text-lg font-semibold">Analysis Progress</h2>
            <button
              onClick={() => {
                setAnalysisResult(null);
                stopPolling();
              }}
              className="p-1 text-slate-400 hover:text-slate-600 dark:hover:text-slate-300"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
          <div className="card-body">
            {/* Progress */}
            <div className="mb-6">
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm font-medium text-slate-700 dark:text-slate-300 capitalize">
                  {analysisResult.stage || 'processing'}
                </span>
                <span className="text-sm text-slate-500 dark:text-slate-400">
                  {analysisResult.progress || 0}%
                </span>
              </div>
              <div className="h-2 bg-slate-200 dark:bg-slate-700 rounded-full overflow-hidden">
                <div
                  className="h-full bg-sentinel-500 transition-all duration-300"
                  style={{ width: `${analysisResult.progress || 0}%` }}
                />
              </div>
              <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
                {analysisResult.message || 'Processing...'}
              </p>
            </div>

            {/* Status Indicator */}
            <div className="flex items-center gap-3 mb-4">
              <span className={clsx(
                'flex items-center gap-2 px-3 py-1 rounded-full text-sm font-medium',
                analysisResult.status === 'completed' && 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400',
                analysisResult.status === 'failed' && 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-400',
                analysisResult.status === 'processing' && 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-400',
                analysisResult.status === 'pending' && 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-400',
              )}>
                {analysisResult.status === 'completed' && <CheckCircle className="w-4 h-4" />}
                {analysisResult.status === 'failed' && <AlertTriangle className="w-4 h-4" />}
                {analysisResult.status === 'processing' && <Loader2 className="w-4 h-4 animate-spin" />}
                {analysisResult.status === 'pending' && <Clock className="w-4 h-4" />}
                {analysisResult.status.charAt(0).toUpperCase() + analysisResult.status.slice(1)}
              </span>
            </div>

            {/* Results */}
            {analysisResult.result && (
              <div className="space-y-4">
                <h3 className="text-lg font-semibold text-slate-900 dark:text-slate-100">Results</h3>

                {/* Prediction */}
                <div className="card p-4">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm text-slate-500 dark:text-slate-400">Prediction</p>
                      <p className="text-2xl font-bold text-slate-900 dark:text-slate-100 capitalize">
                        {analysisResult.result.analysis?.prediction?.label || analysisResult.result.prediction?.label || 'Unknown'}
                      </p>
                    </div>
                    <div className="text-right">
                      <p className="text-sm text-slate-500 dark:text-slate-400">Confidence</p>
                      <p className="text-2xl font-bold text-sentinel-600 dark:text-sentinel-400">
                        {(analysisResult.result.analysis?.confidence || analysisResult.result.confidence || 0) * 100}%
                      </p>
                    </div>
                  </div>
                </div>

                {/* Indicators */}
                {analysisResult.result.analysis?.indicators?.length > 0 && (
                  <div className="space-y-2">
                    <h4 className="font-medium text-slate-900 dark:text-slate-100">Detected Indicators</h4>
                    <div className="flex flex-wrap gap-2">
                      {analysisResult.result.analysis.indicators.map((ind: any, i: number) => (
                        <span key={i} className={clsx(
                          'badge',
                          ind.severity === 'critical' && 'badge-critical',
                          ind.severity === 'high' && 'badge-high',
                          ind.severity === 'medium' && 'badge-medium',
                          ind.severity === 'low' && 'badge-low',
                        )}>
                          {ind.name}: {ind.value}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {/* Evidence */}
                {analysisResult.result.analysis?.evidence?.length > 0 && (
                  <div>
                    <h4 className="font-medium text-slate-900 dark:text-slate-100 mb-2">Supporting Evidence</h4>
                    <ul className="space-y-1">
                      {analysisResult.result.analysis.evidence.map((ev: any, i: number) => (
                        <li key={i} className="text-sm text-slate-600 dark:text-slate-400 flex items-center gap-2">
                          <span className="w-1.5 h-1.5 rounded-full bg-sentinel-500" />
                          {ev.details || ev.type}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {/* Actions */}
                <div className="flex gap-3 pt-4">
                  <button
                    onClick={() => {
                      setAnalysisResult(null);
                      stopPolling();
                    }}
                    className="btn-secondary"
                  >
                    New Analysis
                  </button>
                  <button className="btn-primary">
                    <FileText className="w-4 h-4 mr-2" />
                    View Full Report
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default ThreatScannerPage;