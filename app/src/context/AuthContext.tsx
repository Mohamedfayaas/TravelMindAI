import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import { authAPI } from '@/services/api';
import type { AuthActionResponse } from '@/services/api';
import type { User } from '@/types';
import toast from 'react-hot-toast';
import { clearPrivateTripData } from '@/services/offline-trip-cache';

interface AuthContextType {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  signup: (email: string, password: string) => Promise<AuthActionResponse>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);
const CACHED_USER_KEY = 'travelmind:cached-user';

function getAuthErrorMessage(error: unknown, fallback: string): string {
  if (axios.isAxiosError(error)) {
    if (!error.response) {
      return 'Cannot reach the server. Make sure the backend is running at http://127.0.0.1:8000.';
    }
    const detail = error.response.data?.detail;
    if (typeof detail === 'string') return detail;
  }
  return error instanceof Error ? error.message : fallback;
}

function readCachedUser(): User | null {
  const serialized = localStorage.getItem(CACHED_USER_KEY);
  if (!serialized) return null;
  try {
    const value: unknown = JSON.parse(serialized);
    if (
      !value ||
      typeof value !== 'object' ||
      !('id' in value) ||
      !('email' in value) ||
      typeof value.id !== 'string' ||
      typeof value.email !== 'string'
    ) {
      localStorage.removeItem(CACHED_USER_KEY);
      return null;
    }
    return value as User;
  } catch (error) {
    if (!(error instanceof SyntaxError)) throw error;
    localStorage.removeItem(CACHED_USER_KEY);
    return null;
  }
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(localStorage.getItem('token'));
  const [isLoading, setIsLoading] = useState(true);

  const isAuthenticated = !!token && !!user;

  useEffect(() => {
    const initAuth = async () => {
      const storedToken = localStorage.getItem('token');
      if (storedToken) {
        try {
          const userData = await authAPI.getMe();
          if (userData) {
            localStorage.setItem(CACHED_USER_KEY, JSON.stringify(userData));
            setUser(userData);
            setToken(storedToken);
          } else {
            localStorage.removeItem('token');
            localStorage.removeItem(CACHED_USER_KEY);
            clearPrivateTripData();
          }
        } catch {
          const cachedUser = readCachedUser();
          if (cachedUser) {
            setUser(cachedUser);
            setToken(storedToken);
          } else {
            localStorage.removeItem('token');
            clearPrivateTripData();
          }
        }
      }
      setIsLoading(false);
    };
    initAuth();
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    try {
      const normalizedEmail = email.trim().toLowerCase();
      const response = await authAPI.login(normalizedEmail, password);
      localStorage.setItem('token', response.access_token);
      const userData = await authAPI.getMe();
      if (!userData) {
        throw new Error('Unable to fetch user after login');
      }
      const previousUser = readCachedUser();
      if (previousUser && previousUser.id !== userData.id) {
        clearPrivateTripData(previousUser.id);
      }
      localStorage.setItem(CACHED_USER_KEY, JSON.stringify(userData));
      setToken(response.access_token);
      setUser(userData);
      toast.success('Welcome back!');
    } catch (error) {
      const message = getAuthErrorMessage(error, 'Login failed');
      toast.error(message);
      throw error;
    }
  }, []);

  const signup = useCallback(async (email: string, password: string) => {
    try {
      const normalizedEmail = email.trim().toLowerCase();
      const response = await authAPI.signup(normalizedEmail, password);
      toast.success(response.message);
      return response;
    } catch (error) {
      const message = getAuthErrorMessage(error, 'Signup failed');
      toast.error(message);
      throw error;
    }
  }, []);

  const logout = useCallback(() => {
    clearPrivateTripData(user?.id);
    localStorage.removeItem('token');
    localStorage.removeItem(CACHED_USER_KEY);
    setToken(null);
    setUser(null);
    toast.success('Logged out successfully');
  }, [user?.id]);

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated,
        isLoading,
        login,
        signup,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
