import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../../services/api';
import { useAuth } from '../../contexts/AuthContext';
import { clsx } from 'clsx';
import {
  User,
  Lock,
  Bell,
  Shield,
  Palette,
  Moon,
  Sun,
  Loader2,
  Save,
  AlertCircle,
  CheckCircle,
} from 'lucide-react';
import { toast } from 'react-hot-toast';
import { LoadingSpinner } from '../../components/ui/LoadingSpinner';

const profileSchema = z.object({
  full_name: z.string().min(2, 'Name must be at least 2 characters'),
  email: z.string().email('Invalid email address'),
});

const passwordSchema = z.object({
  current_password: z.string().min(1, 'Current password is required'),
  new_password: z.string().min(8, 'Password must be at least 8 characters'),
  confirm_password: z.string(),
}).refine((data) => data.new_password === data.confirm_password, {
  message: 'Passwords do not match',
  path: ['confirm_password'],
});

const notificationSchema = z.object({
  email_notifications: z.boolean().default(true),
  case_updates: z.boolean().default(true),
  threat_alerts: z.boolean().default(true),
  weekly_reports: z.boolean().default(false),
});

const appearanceSchema = z.object({
  theme: z.enum(['light', 'dark', 'system']).default('system'),
  compact_mode: z.boolean().default(false),
  animations: z.boolean().default(true),
});

type ProfileFormData = z.infer<typeof profileSchema>;
type PasswordFormData = z.infer<typeof passwordSchema>;
type NotificationFormData = z.infer<typeof notificationSchema>;
type AppearanceFormData = z.infer<typeof appearanceSchema>;

export function SettingsPage() {
  const { user, refreshUser } = useAuth();
  const queryClient = useQueryClient();

  const profileForm = useForm<ProfileFormData>({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      full_name: user?.full_name || '',
      email: user?.email || '',
    },
  });

  const passwordForm = useForm<PasswordFormData>({
    resolver: zodResolver(passwordSchema),
  });

  const notificationForm = useForm<NotificationFormData>({
    resolver: zodResolver(notificationSchema),
    defaultValues: {
      email_notifications: true,
      case_updates: true,
      threat_alerts: true,
      weekly_reports: false,
    },
  });

  const appearanceForm = useForm<AppearanceFormData>({
    resolver: zodResolver(appearanceSchema),
    defaultValues: {
      theme: 'system',
      compact_mode: false,
      animations: true,
    },
  });

  const profileMutation = useMutation({
    mutationFn: async (data: ProfileFormData) => {
      // API call would go here
      return data;
    },
    onSuccess: () => {
      toast.success('Profile updated');
      refreshUser();
    },
    onError: () => toast.error('Failed to update profile'),
  });

  const passwordMutation = useMutation({
    mutationFn: async (data: PasswordFormData) => {
      // API call would go here
      return data;
    },
    onSuccess: () => {
      toast.success('Password changed');
      passwordForm.reset();
    },
    onError: () => toast.error('Failed to change password'),
  });

  const notificationMutation = useMutation({
    mutationFn: async (data: NotificationFormData) => data,
    onSuccess: () => toast.success('Notification preferences saved'),
  });

  const appearanceMutation = useMutation({
    mutationFn: async (data: AppearanceFormData) => data,
    onSuccess: (data) => {
      if (data.theme !== 'system') {
        document.documentElement.classList.toggle('dark', data.theme === 'dark');
        localStorage.setItem('darkMode', data.theme === 'dark');
      }
      toast.success('Appearance settings saved');
    },
  });

  const tabs = [
    { id: 'profile', label: 'Profile', icon: <User className="w-4 h-4" /> },
    { id: 'security', label: 'Security', icon: <Lock className="w-4 h-4" /> },
    { id: 'notifications', label: 'Notifications', icon: <Bell className="w-4 h-4" /> },
    { id: 'appearance', label: 'Appearance', icon: <Palette className="w-4 h-4" /> },
  ];

  const [activeTab, setActiveTab] = useState<'profile' | 'security' | 'notifications' | 'appearance'>('profile');

  return (
    <div className="space-y-6 animate-in">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100">Settings</h1>
        <p className="text-slate-500 dark:text-slate-400 mt-1">
          Manage your account and preferences
        </p>
      </div>

      <div className="border-b border-slate-200 dark:border-slate-700">
        <nav className="flex gap-1 px-4" aria-label="Settings sections">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as any)}
              className={clsx(
                'px-4 py-3 text-sm font-medium transition-colors border-b-2 -mb-px flex items-center gap-2',
                activeTab === tab.id
                  ? 'text-sentinel-600 dark:text-sentinel-400 border-sentinel-500'
                  : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-300 border-transparent'
              )}
            >
              {tab.icon}
              {tab.label}
            </button>
          ))}
        </nav>
      </div>

      {activeTab === 'profile' && (
        <ProfileTab form={profileForm} mutation={profileMutation} />
      )}
      {activeTab === 'security' && (
        <SecurityTab form={passwordForm} mutation={passwordMutation} />
      )}
      {activeTab === 'notifications' && (
        <NotificationsTab form={notificationForm} mutation={notificationMutation} />
      )}
      {activeTab === 'appearance' && (
        <AppearanceTab form={appearanceForm} mutation={appearanceMutation} />
      )}
    </div>
  );
}

function ProfileTab({ form, mutation }: { form: any; mutation: any }) {
  const onSubmit = (data: any) => mutation.mutate(data);

  return (
    <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-6 max-w-xl">
      <div className="card">
        <div className="card-header">
          <h2 className="text-lg font-semibold">Profile Information</h2>
        </div>
        <div className="card-body space-y-6">
          <div>
            <label className="label">Full Name</label>
            <input
              {...form.register('full_name')}
              className="input"
              disabled={mutation.isPending}
            />
          </div>
          <div>
            <label className="label">Email Address</label>
            <input
              {...form.register('email')}
              type="email"
              className="input"
              disabled={mutation.isPending}
            />
          </div>
          <div className="flex gap-4 pt-4">
            <button type="submit" className="btn-primary" disabled={mutation.isPending}>
              {mutation.isPending ? (
                <>
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                  Saving...
                </>
              ) : (
                <>
                  <Save className="w-4 h-4 mr-2" />
                  Save Changes
                </>
              )}
            </button>
          </div>
        </div>
      </div>
    </form>
  );
}

function SecurityTab({ form, mutation }: { form: any; mutation: any }) {
  const onSubmit = (data: any) => mutation.mutate(data);

  return (
    <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-6 max-w-xl">
      <div className="card">
        <div className="card-header">
          <h2 className="text-lg font-semibold">Change Password</h2>
          <p className="text-slate-500 dark:text-slate-400 mt-1 text-sm">
            Your password must be at least 8 characters long
          </p>
        </div>
        <div className="card-body space-y-6">
          <div>
            <label className="label">Current Password</label>
            <input
              {...form.register('current_password')}
              type="password"
              className="input"
              disabled={mutation.isPending}
            />
          </div>
          <div>
            <label className="label">New Password</label>
            <input
              {...form.register('new_password')}
              type="password"
              className="input"
              disabled={mutation.isPending}
            />
          </div>
          <div>
            <label className="label">Confirm New Password</label>
            <input
              {...form.register('confirm_password')}
              type="password"
              className="input"
              disabled={mutation.isPending}
            />
          </div>
          <div className="pt-4">
            <button type="submit" className="btn-primary" disabled={mutation.isPending}>
              {mutation.isPending ? (
                <>
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                  Updating...
                </>
              ) : (
                <>
                  <Shield className="w-4 h-4 mr-2" />
                  Update Password
                </>
              )}
            </button>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h2 className="text-lg font-semibold">Two-Factor Authentication</h2>
        </div>
        <div className="card-body">
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium text-slate-900 dark:text-slate-100">Two-Factor Authentication (2FA)</p>
              <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
                Add an extra layer of security to your account
              </p>
            </div>
            <button className="btn-secondary" disabled>
              <Shield className="w-4 h-4 mr-2" />
              Enable 2FA
            </button>
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-2">
            Coming soon: Support for authenticator apps (TOTP) and security keys
          </p>
        </div>
      </div>

      <div className="card border-red-200 dark:border-red-800">
        <div className="card-header">
          <h2 className="text-lg font-semibold text-red-700 dark:text-red-400 flex items-center gap-2">
            <AlertCircle className="w-5 h-5" />
            Danger Zone
          </h2>
        </div>
        <div className="card-body">
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium text-slate-900 dark:text-slate-100">Delete Account</p>
              <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
                Permanently delete your account and all associated data. This action cannot be undone.
              </p>
            </div>
            <button className="btn-danger">Delete Account</button>
          </div>
        </div>
      </div>
  </form>
  );
}

function NotificationsTab({ form, mutation }: { form: any; mutation: any }) {
  const onSubmit = (data: any) => mutation.mutate(data);

  return (
    <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-6 max-w-xl">
      <div className="card">
        <div className="card-header">
          <h2 className="text-lg font-semibold">Email Notifications</h2>
        </div>
        <div className="card-body space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium text-slate-900 dark:text-slate-100">All Email Notifications</p>
              <p className="text-sm text-slate-500 dark:text-slate-400">Master toggle for all email notifications</p>
            </div>
            <input
              {...form.register('email_notifications')}
              type="checkbox"
              className="w-5 h-5 rounded border-slate-300 text-sentinel-600 focus:ring-sentinel-500"
            />
          </div>
          <div className="border-t border-slate-200 dark:border-slate-700 pt-6 space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="font-medium text-slate-900 dark:text-slate-100">Case Updates</p>
                <p className="text-sm text-slate-500 dark:text-slate-400">New evidence, notes, or status changes</p>
              </div>
              <input {...form.register('case_updates')} type="checkbox" className="w-5 h-5 rounded border-slate-300 text-sentinel-600 focus:ring-sentinel-500" defaultChecked />
            </div>
            <div className="flex items-center justify-between">
              <div>
                <p className="font-medium text-slate-900 dark:text-slate-100">Threat Alerts</p>
                <p className="text-sm text-slate-500 dark:text-slate-400">High-severity threat intelligence matches</p>
              </div>
              <input {...form.register('threat_alerts')} type="checkbox" className="w-5 h-5 rounded border-slate-300 text-sentinel-600 focus:ring-sentinel-500" defaultChecked />
            </div>
            <div className="flex items-center justify-between">
              <div>
                <p className="font-medium text-slate-900 dark:text-slate-100">Weekly Reports</p>
                <p className="text-sm text-slate-500 dark:text-slate-400">Weekly summary of your investigations</p>
              </div>
              <input {...form.register('weekly_reports')} type="checkbox" className="w-5 h-5 rounded border-slate-300 text-sentinel-600 focus:ring-sentinel-500" />
            </div>
          </div>
          <button type="submit" className="btn-primary">
            <Save className="w-4 h-4 mr-2" />
            Save Preferences
          </button>
        </div>
      </div>
    </form>
  );
}

function AppearanceTab({ form, mutation }: { form: any; mutation: any }) {
  const onSubmit = (data: any) => {
    mutation.mutate(data);
    if (data.theme !== 'system') {
      document.documentElement.classList.toggle('dark', data.theme === 'dark');
      localStorage.setItem('darkMode', data.theme === 'dark');
    }
  };

  return (
    <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-6 max-w-xl">
      <div className="card">
        <div className="card-header">
          <h2 className="text-lg font-semibold">Theme</h2>
          <p className="text-slate-500 dark:text-slate-400 mt-1 text-sm">
            Choose your preferred color scheme
          </p>
        </div>
        <div className="card-body space-y-4">
          <div className="grid grid-cols-3 gap-4">
            {['light', 'dark', 'system'].map((theme) => (
              <label key={theme} className={clsx(
                'relative cursor-pointer',
                form.watch('theme') === theme && 'ring-2 ring-sentinel-500'
              )}>
                <input
                  {...form.register('theme')}
                  type="radio"
                  value={theme}
                  className="sr-only"
                />
                <div className={clsx(
                  'p-6 rounded-xl border-2 transition-all',
                  form.watch('theme') === theme
                    ? 'border-sentinel-500 bg-sentinel-50 dark:bg-sentinel-900/30'
                    : 'border-slate-200 dark:border-slate-700 hover:border-sentinel-300'
                )}>
                  <div className="flex items-center justify-center gap-2 mb-3">
                    {theme === 'light' && <Sun className="w-6 h-6 text-yellow-500" />}
                    {theme === 'dark' && <Moon className="w-6 h-6 text-blue-500" />}
                    {theme === 'system' && (
                      <svg className="w-6 h-6 text-slate-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 7.5L19.5 17.25M9 16.5L19.5 6" />
                      </svg>
                    )}
                  </div>
                  <span className="text-sm font-medium capitalize text-slate-700 dark:text-slate-300">{theme}</span>
                </div>
              </label>
            ))}
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h2 className="text-lg font-semibold">Display Options</h2>
        </div>
        <div className="card-body space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium text-slate-900 dark:text-slate-100">Compact Mode</p>
              <p className="text-sm text-slate-500 dark:text-slate-400">Reduce spacing for denser information density</p>
            </div>
            <input {...form.register('compact_mode')} type="checkbox" className="w-5 h-5 rounded border-slate-300 text-sentinel-600 focus:ring-sentinel-500" />
          </div>
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium text-slate-900 dark:text-slate-100">Animations</p>
              <p className="text-sm text-slate-500 dark:text-slate-400">Enable UI transitions and animations</p>
            </div>
            <input {...form.register('animations')} type="checkbox" className="w-5 h-5 rounded border-slate-300 text-sentinel-600 focus:ring-sentinel-500" defaultChecked />
          </div>
        </div>
      </div>
  </form>
  );
}

export default SettingsPage;