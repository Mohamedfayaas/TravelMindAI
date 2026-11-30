import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import { authAPI } from '@/services/api';
import type { User } from '@/types';
import toast from 'react-hot-toast';
import { clearPrivateTripData } from '@/services/offline-trip-cache';

interface AuthContextType {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  signup: (email: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);
const CACHED_USER_KEY = 'travelmind:cached-user';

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
      const response = await authAPI.login(email, password);
      const userData = await authAPI.getMe();
      if (!userData) {
        throw new Error('Unable to fetch user after login');
      }
      const previousUser = readCachedUser();
      if (previousUser && previousUser.id !== userData.id) {
        clearPrivateTripData(previousUser.id);
      }
      localStorage.setItem('token', response.access_token);
      localStorage.setItem(CACHED_USER_KEY, JSON.stringify(userData));
      setToken(response.access_token);
      setUser(userData);
      toast.success('Welcome back!');
    } catch (error) {
      const message = axios.isAxiosError(error)
        ? error.response?.data?.detail ?? error.message
        : error instanceof Error
        ? error.message
        : 'Login failed';
      toast.error(message);
      throw error;
    }
  }, []);

  const signup = useCallback(async (email: string, password: string) => {
    try {
      const response = await authAPI.signup(email, password);
      const userData = await authAPI.getMe();
      if (!userData) {
        throw new Error('Unable to fetch user after signup');
      }
      const previousUser = readCachedUser();
      if (previousUser && previousUser.id !== userData.id) {
        clearPrivateTripData(previousUser.id);
      }
      localStorage.setItem('token', response.access_token);
      localStorage.setItem(CACHED_USER_KEY, JSON.stringify(userData));
      setToken(response.access_token);
      setUser(userData);
      toast.success('Account created successfully!');
    } catch (error) {
      const message = axios.isAxiosError(error)
        ? error.response?.data?.detail ?? error.message
        : error instanceof Error
        ? error.message
        : 'Signup failed';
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
