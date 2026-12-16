import { Link, NavLink } from 'react-router-dom';
import { useAuth } from '../../contexts/AuthContext';
import { useAuthStore } from '../../store/authStore';
import { clsx } from 'clsx';
import {
  LayoutDashboard,
  Search,
  FileText,
  GitBranch,
  BarChart3,
  Settings,
  ChevronLeft,
  ChevronRight,
  User,
  LogOut,
} from 'lucide-react';

const navigation = [
  { name: 'Dashboard', href: '/', icon: LayoutDashboard },
  { name: 'Threat Scanner', href: '/scanner', icon: Search },
  { name: 'Cases', href: '/cases', icon: FileText },
  { name: 'Graph Explorer', href: '/graph', icon: GitBranch },
  { name: 'Model Monitoring', href: '/models', icon: BarChart3 },
  { name: 'Settings', href: '/settings', icon: Settings },
];

export function Sidebar() {
  const { isSidebarOpen, toggleSidebar, user, logout } = useAuth();
  const { isSidebarOpen: storeSidebarOpen, setSidebarOpen } = useAuthStore();

  const handleToggle = () => {
    toggleSidebar();
    setSidebarOpen(!storeSidebarOpen);
  };

  return (
    <>
      {/* Mobile overlay */}
      <div
        className={clsx(
          'fixed inset-0 z-40 bg-black/50 lg:hidden transition-opacity',
          isSidebarOpen ? 'opacity-100' : 'opacity-0 pointer-events-none'
        )}
        onClick={handleToggle}
        aria-hidden="true"
      />

      {/* Sidebar */}
      <aside
        className={clsx(
          'fixed lg:static inset-y-0 left-0 z-50 flex flex-col bg-white dark:bg-slate-900 border-r border-slate-200 dark:border-slate-800 transition-all duration-300 ease-in-out',
          isSidebarOpen ? 'w-64' : 'w-20',
        )}
        aria-label="Main navigation"
      >
        {/* Logo */}
        <div className="flex items-center justify-between h-16 px-4 border-b border-slate-200 dark:border-slate-800">
          <Link to="/" className="flex items-center gap-2 text-sentinel-600 dark:text-sentinel-400">
            <svg className="w-8 h-8" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
              <rect width="32" height="32" rx="8" fill="currentColor"/>
              <path d="M16 8L22 16L16 24V8Z" fill="white"/>
            </svg>
            <span className={clsx('font-bold text-xl transition-opacity', isSidebarOpen ? 'opacity-100' : 'opacity-0')}>
              SENTINEL
            </span>
          </Link>
          <button
            onClick={handleToggle}
            className="lg:hidden p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800"
            aria-label={isSidebarOpen ? 'Collapse sidebar' : 'Expand sidebar'}
          >
            {isSidebarOpen ? (
              <ChevronLeft className="w-5 h-5 text-slate-500" />
            ) : (
              <ChevronRight className="w-5 h-5 text-slate-500" />
            )}
          </button>
        </div>

        {/* Navigation */}
        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto" aria-label="Main">
          <ul className="space-y-1" role="list">
            {navigation.map((item) => (
              <li key={item.name}>
                <NavLink
                  to={item.href}
                  className={({ isActive }) =>
                    clsx(
                      'sidebar-link',
                      isActive && 'sidebar-link-active',
                      !isSidebarOpen && 'justify-center px-3',
                    )
                  }
                  title={isSidebarOpen ? undefined : item.name}
                >
                  <item.icon className="w-5 h-5 flex-shrink-0" aria-hidden="true" />
                  <span className={clsx('transition-opacity', isSidebarOpen ? 'opacity-100' : 'opacity-0')}>
                    {item.name}
                  </span>
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>

        {/* User section */}
        <div className="p-3 border-t border-slate-200 dark:border-slate-800">
          <div className={clsx('flex items-center gap-3', !isSidebarOpen && 'justify-center')}>
            <div className="w-9 h-9 rounded-full bg-sentinel-100 dark:bg-sentinel-900/30 flex items-center justify-center flex-shrink-0">
              <User className="w-5 h-5 text-sentinel-600 dark:text-sentinel-400" />
            </div>
            <div className={clsx('flex-1 min-w-0', isSidebarOpen ? 'block' : 'hidden')}>
              <p className="text-sm font-medium text-slate-900 dark:text-slate-100 truncate">
                {user?.full_name || 'Analyst'}
              </p>
              <p className="text-xs text-slate-500 dark:text-slate-400 truncate capitalize">
                {user?.role || 'analyst'}
              </p>
            </div>
          </div>
          <div className="mt-3 space-y-1">
            <Link
              to="/settings"
              className={clsx('sidebar-link', !isSidebarOpen && 'justify-center px-3')}
              title={isSidebarOpen ? undefined : 'Settings'}
            >
              <Settings className="w-5 h-5 flex-shrink-0" />
              <span className={clsx('transition-opacity', isSidebarOpen ? 'opacity-100' : 'opacity-0')}>
                Settings
              </span>
            </Link>
            <button
              onClick={logout}
              className={clsx('sidebar-link text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-900/30', !isSidebarOpen && 'justify-center px-3')}
              title={isSidebarOpen ? undefined : 'Sign out'}
            >
              <LogOut className="w-5 h-5 flex-shrink-0" />
              <span className={clsx('transition-opacity', isSidebarOpen ? 'opacity-100' : 'opacity-0')}>
                Sign Out
              </span>
            </button>
          </div>
        </div>
      </aside>
    </>
  );
}

export default Sidebar;