/**
 * DocuChat AI — Auth Store (Zustand)
 * Global authentication state management.
 */
import { create } from 'zustand';
import { authAPI } from '@/lib/api';

interface User {
  id: string;
  email: string;
  full_name: string;
  plan: 'free' | 'pro';
  monthly_messages: number;
  storage_used_bytes: number;
  storage_used_mb: number;
  created_at: string;
}

interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;

  login: (email: string, password: string) => Promise<void>;
  register: (email: string, fullName: string, password: string, passwordConfirm: string) => Promise<void>;
  logout: () => void;
  fetchProfile: () => Promise<void>;
  clearError: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  isAuthenticated: typeof window !== 'undefined' ? !!localStorage.getItem('access_token') : false,
  isLoading: false,
  error: null,

  login: async (email: string, password: string) => {
    set({ isLoading: true, error: null });
    try {
      const response = await authAPI.login({ email, password });
      const { access, refresh } = response.data;

      localStorage.setItem('access_token', access);
      localStorage.setItem('refresh_token', refresh);

      // Fetch user profile
      const profileResponse = await authAPI.getProfile();

      set({
        user: profileResponse.data,
        isAuthenticated: true,
        isLoading: false,
      });
    } catch (error: any) {
      const message = error.response?.data?.detail || 'Invalid credentials. Please try again.';
      set({ error: message, isLoading: false });
      throw error;
    }
  },

  register: async (email: string, fullName: string, password: string, passwordConfirm: string) => {
    set({ isLoading: true, error: null });
    try {
      await authAPI.register({
        email,
        full_name: fullName,
        password,
        password_confirm: passwordConfirm,
      });

      // Auto-login after registration
      const loginResponse = await authAPI.login({ email, password });
      const { access, refresh } = loginResponse.data;

      localStorage.setItem('access_token', access);
      localStorage.setItem('refresh_token', refresh);

      const profileResponse = await authAPI.getProfile();
      set({
        user: profileResponse.data,
        isAuthenticated: true,
        isLoading: false,
      });
    } catch (error: any) {
      const message = error.response?.data?.email?.[0] ||
                      error.response?.data?.password?.[0] ||
                      error.response?.data?.detail ||
                      'Registration failed. Please try again.';
      set({ error: message, isLoading: false });
      throw error;
    }
  },

  logout: () => {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    set({ user: null, isAuthenticated: false });
    window.location.href = '/';
  },

  fetchProfile: async () => {
    try {
      const response = await authAPI.getProfile();
      set({ user: response.data, isAuthenticated: true });
    } catch {
      set({ user: null, isAuthenticated: false });
    }
  },

  clearError: () => set({ error: null }),
}));
