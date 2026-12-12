import axios from 'axios';
import { clearPrivateTripData } from '@/services/offline-trip-cache';
import type {
  TripFormData,
  UserPreferences,
  Trip,
  DayItinerary,
  TripVariant,
  User,
  Collaborator,
  CollaborationInviteRequest,
  CollaborationComment,
  CollaborationCommentRequest,
  SharedExpense,
  ActivitySuggestion,
  ActivitySuggestionRequest,
  CollaborationExpenseRequest,
  AdminOverview,
  ErrorLog,
  PackingAssistantResult,
} from '@/types';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';

// Create axios instance
export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (axios.isAxiosError(error) && error.response?.status === 401) {
      localStorage.removeItem('token');
      localStorage.removeItem('travelmind:cached-user');
      clearPrivateTripData();
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

interface TokenResponse {
  access_token: string;
  refresh_token?: string;
  token_type: string;
}

export interface AuthActionResponse {
  message: string;
  debug_action_url?: string | null;
}

export const authAPI = {
  signup: async (email: string, password: string) => {
    const response = await api.post<AuthActionResponse>('/auth/signup', {
      email,
      password,
    });
    return response.data;
  },

  verifyEmail: async (token: string) => {
    const response = await api.post<AuthActionResponse>('/auth/verify-email', { token });
    return response.data;
  },

  resendVerification: async (email: string) => {
    const response = await api.post<AuthActionResponse>('/auth/verify-email/resend', { email });
    return response.data;
  },

  requestPasswordReset: async (email: string) => {
    const response = await api.post<AuthActionResponse>('/auth/password-reset/request', { email });
    return response.data;
  },

  confirmPasswordReset: async (token: string, password: string) => {
    const response = await api.post<AuthActionResponse>('/auth/password-reset/confirm', {
      token,
      password,
    });
    return response.data;
  },

  exportData: async () => {
    const response = await api.get<Blob>('/auth/me/export', { responseType: 'blob' });
    return response.data;
  },

  requestAccountDeletion: async () => {
    const response = await api.post<AuthActionResponse>('/auth/me/delete');
    return response.data;
  },

  restoreAccount: async (token: string) => {
    const response = await api.post<AuthActionResponse>('/auth/restore-account', { token });
    return response.data;
  },

  login: async (email: string, password: string) => {
    const response = await api.post<TokenResponse>('/auth/login', {
      email,
      password,
    });
    return response.data;
  },

  getMe: async () => {
    try {
      const response = await api.get<User>('/auth/me');
      return response.data;
    } catch (error) {
      if (axios.isAxiosError(error) && error.response?.status === 401) {
        return null;
      }
      throw error;
    }
  },
};

export const tripsAPI = {
  surpriseDestination: async (preferences: {
    budget: number;
    start_date?: string;
    end_date?: string;
    interests: string[];
  }) => {
    const response = await api.post<{ destination: string; reason?: string }>(
      '/trips/surprise-me',
      preferences
    );
    return response.data;
  },

  getBudgetAnalysis: async (tripId: string) => {
    try {
      const response = await api.get(`/budget/${tripId}`);
      return response.data;
    } catch (error) {
      if (axios.isAxiosError(error)) {
        const backendMessage = error.response?.data?.detail || error.message;
        throw new Error(backendMessage || 'Unable to load budget analysis');
      }
      throw error;
    }
  },

  generateTrip: async (formData: TripFormData) => {
    try {
      const response = await api.post<Trip>('/trips/generate', formData);
      return response.data;
    } catch (error) {
      if (axios.isAxiosError(error)) {
        const backendMessage =
          error.response?.data?.error || error.response?.data?.detail;
        throw new Error(backendMessage || error.message);
      }
      throw error;
    }
  },

  getTrips: async () => {
    const response = await api.get<{ items: Trip[] }>('/trips');
    return response.data.items;
  },

  getTrip: async (id: string) => {
    const response = await api.get<Trip>(`/trips/${id}`);
    return response.data;
  },

  deleteTrip: async (id: string) => {
    await api.delete(`/trips/${id}`);
  },

  refineTrip: async (id: string, message: string) => {
    const response = await api.post<{ updated_days: DayItinerary[] }>(`/trips/${id}/refine`, {
      message,
    });
    return response.data.updated_days;
  },

  exportPDF: async (id: string) => {
    const response = await api.get<Blob>(`/trips/${id}/export-pdf`, {
      responseType: 'blob',
    });
    return response.data;
  },

  generateVariants: async (formData: TripFormData) => {
    const response = await api.post<TripVariant[]>('/trips/generate-variants', formData);
    return response.data;
  },

  getPackingAssistant: async (tripId: string, weather?: string) => {
    const query = weather ? `?weather=${encodeURIComponent(weather)}` : "";
    const response = await api.get<PackingAssistantResult>(`/trips/${tripId}/packing-assistant${query}`);
    return response.data;
  },

  applyPackingAssistant: async (tripId: string, items: { item_name: string; category: string }[]) => {
    const response = await api.post(`/trips/${tripId}/packing-assistant/apply`, {
      items,
    });
    return response.data;
  },

  getRiskAnalysis: async (tripId: string) => {
    const response = await api.get(`/trips/${tripId}/risk-analysis`);
    return response.data;
  },

  getCollaborators: async (tripId: string) => {
    const response = await api.get<Collaborator[]>(`/trips/${tripId}/collaborators`);
    return response.data;
  },

  inviteCollaborator: async (tripId: string, payload: CollaborationInviteRequest) => {
    const response = await api.post<Collaborator>(`/trips/${tripId}/collaborators`, payload);
    return response.data;
  },

  getComments: async (tripId: string) => {
    const response = await api.get<CollaborationComment[]>(`/trips/${tripId}/comments`);
    return response.data;
  },

  addComment: async (tripId: string, payload: CollaborationCommentRequest) => {
    const response = await api.post<CollaborationComment>(`/trips/${tripId}/comments`, payload);
    return response.data;
  },

  getExpenses: async (tripId: string) => {
    const response = await api.get<SharedExpense[]>(`/trips/${tripId}/expenses`);
    return response.data;
  },

  addExpense: async (tripId: string, payload: CollaborationExpenseRequest) => {
    const response = await api.post<SharedExpense>(`/trips/${tripId}/expenses`, payload);
    return response.data;
  },

  getActivitySuggestions: async (tripId: string) => {
    const response = await api.get<ActivitySuggestion[]>(`/trips/${tripId}/activity-suggestions`);
    return response.data;
  },

  addActivitySuggestion: async (tripId: string, payload: ActivitySuggestionRequest) => {
    const response = await api.post<ActivitySuggestion>(`/trips/${tripId}/activity-suggestions`, payload);
    return response.data;
  },

  voteOnActivitySuggestion: async (tripId: string, suggestionId: number, voteValue: -1 | 0 | 1) => {
    const response = await api.post(`/trips/${tripId}/activity-suggestions/${suggestionId}/vote`, {
      vote_value: voteValue,
    });
    return response.data;
  },
};

export const userAPI = {
  getPreferences: async () => {
    const response = await api.get<UserPreferences>('/user/preferences');
    return response.data;
  },

  updatePreferences: async (preferences: UserPreferences) => {
    const response = await api.put<UserPreferences>('/user/preferences', preferences);
    return response.data;
  },
};

export const adminAPI = {
  getOverview: async () => {
    const response = await api.get<AdminOverview>('/admin/overview');
    return response.data;
  },

  getErrorLogs: async (limit = 50, offset = 0) => {
    const response = await api.get<ErrorLog[]>(`/admin/error-logs?limit=${limit}&offset=${offset}`);
    return response.data;
  },
};

export const realtimeAPI = {
  getWeather: async (lat: number, lon: number) => {
    const response = await api.get('/realtime/weather', { params: { lat, lon } });
    return response.data; // contains { raw, normalized }
  },
  getForecast: async (lat: number, lon: number, days = 5) => {
    const response = await api.get('/realtime/forecast', { params: { lat, lon, days } });
    return response.data;
  },
  getAirQuality: async (lat: number, lon: number) => {
    const response = await api.get('/realtime/air-quality', { params: { lat, lon } });
    return response.data;
  },
  getRate: async (base: string, target: string) => {
    const response = await api.get<{ base: string; target: string; rate: number }>(
      '/realtime/currency/rate',
      { params: { base, target } },
    );
    return response.data;
  },
  convert: async (amount: number, base: string, target: string) => {
    const response = await api.get('/realtime/currency/convert', { params: { amount, base, target } });
    return response.data;
  },
  geocode: async (q: string) => {
    const response = await api.get('/realtime/geocode', { params: { q } });
    return response.data;
  },
  reverseGeocode: async (lat: number, lon: number) => {
    const response = await api.get('/realtime/reverse-geocode', { params: { lat, lon } });
    return response.data;
  },
};
