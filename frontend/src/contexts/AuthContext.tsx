import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import { useAuthStore } from '../store/authStore';
import { api } from '../services/api';
import { type User } from '../types/auth';

interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  isSidebarOpen: boolean;
  login: (email: string, password: string, rememberMe?: boolean) => Promise<void>;
  register: (data: { email: string; password: string; full_name: string; role?: string }) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
  toggleSidebar: () => void;
  setSidebarOpen: (open: boolean) => void;
}

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const {
    user,
    accessToken,
    refreshToken,
    isAuthenticated,
    isSidebarOpen,
    setAuth,
    setTokens,
    setUser,
    logout: logoutStore,
    toggleSidebar,
    setSidebarOpen,
    hydrate,
  } = useAuthStore();

  const [isLoading, setIsLoading] = useState(true);

  // Hydrate on mount
  useEffect(() => {
    hydrate();
    if (accessToken) {
      refreshUser().finally(() => setIsLoading(false));
    } else {
      setIsLoading(false);
    }
  }, [accessToken]);

  const refreshUser = async () => {
    if (!accessToken) return;
    try {
      const response = await api.getMe();
      setUser(response.data);
    } catch (error) {
      // Token might be expired, try refresh
      if (refreshToken) {
        try {
          const response = await api.refresh(refreshToken);
          setTokens(response.access_token, response.refresh_token);
          const meResponse = await api.getMe();
          setUser(meResponse.data);
        } catch (refreshError) {
          logoutStore();
        }
      } else {
        logoutStore();
      }
    }
  };

  const login = async (email: string, password: string, rememberMe = false) => {
    setIsLoading(true);
    try {
      const response = await api.login(email, password, rememberMe);
      setAuth(response.data.user, response.data.access_token, response.data.refresh_token);
    } catch (error) {
      setIsLoading(false);
      throw error;
    } finally {
      setIsLoading(false);
    }
  };

  const register = async (data: { email: string; password: string; full_name: string; role?: string }) => {
    setIsLoading(true);
    try {
      const response = await api.register(data);
      setAuth(response.data.user, response.data.access_token, response.data.refresh_token);
    } catch (error) {
      setIsLoading(false);
      throw error;
    } finally {
      setIsLoading(false);
    }
  };

  const logout = async () => {
    setIsLoading(true);
    try {
      await api.logout();
    } catch (error) {
      // Ignore logout API errors
    } finally {
      logoutStore();
      setIsLoading(false);
    }
  };

  const value: AuthContextType = {
    user,
    isAuthenticated,
    isLoading,
    isSidebarOpen,
    login,
    register,
    logout,
    refreshUser,
    toggleSidebar,
    setSidebarOpen,
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}