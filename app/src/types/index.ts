export interface User {
  id: string;
  email: string;
  role?: 'user' | 'admin';
  name?: string;
  avatar?: string;
}

export interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
}

export interface Trip {
  id: string;
  destination: string;
  start_date: string;
  end_date: string;
  budget: number;
  interests: string[];
  travelers: number;
  thumbnail?: string;
  created_at: string;
  status: 'generating' | 'completed' | 'failed';
  itinerary_days?: DayItinerary[];
}

export interface DayItinerary {
  id?: number;
  trip_id?: number;
  day_number: number;
  title: string;
  activities: Activity[];
  meal_suggestions: Meals;
  estimated_cost: number;
  location_lat?: number;
  location_lng?: number;
  location_name?: string;
}

export interface Activity {
  id: string;
  time: string;
  title: string;
  description: string;
  type: 'sightseeing' | 'food' | 'adventure' | 'relaxation' | 'culture' | 'shopping' | 'transit';
  cost: number;
  location?: {
    lat: number;
    lng: number;
    name: string;
  };
  duration: string;
}

export interface Meals {
  breakfast?: string;
  lunch?: string;
  dinner?: string;
}

export interface TripFormData {
  destination: string;
  start_date: string;
  end_date: string;
  budget: number;
  interests: string[];
  travelers: number;
}

export interface UserPreferences {
  dietary_restrictions: string[];
  travel_style: 'budget' | 'luxury' | 'adventure' | 'relaxed';
  preferred_pace: 'relaxed' | 'moderate' | 'packed';
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
}

export interface TripVariant {
  id: string;
  name: 'Budget' | 'Mid-Range' | 'Luxury';
  total_cost: number;
  highlights: string[];
  days: DayItinerary[];
}

export interface RiskAnalysisResult {
  risk_score: number;
  risk_level: string;
  summary: string;
  safety_meter: number;
  risk_factors: string[];
  suggested_actions: string[];
  emergency_contacts: {
    police: string;
    ambulance: string;
    embassy_advice: string;
  };
}

export interface Collaborator {
  id: number;
  user_id: number;
  email: string;
  role: 'viewer' | 'editor';
  is_active: boolean;
  added_at: string;
}

export interface CollaborationComment {
  id: number;
  trip_id: number;
  user_id: number;
  user_email: string;
  itinerary_day_id?: number;
  message: string;
  created_at: string;
}

export interface SharedExpense {
  id: number;
  trip_id: number;
  description: string;
  amount: number;
  paid_by_user_id?: number;
  paid_by_user_email?: string;
  split_with: number[];
  per_person_share: number;
  created_at: string;
}

export interface ActivitySuggestion {
  id: number;
  trip_id: number;
  itinerary_day_id: number;
  suggested_by_user_id: number;
  suggested_by_email: string;
  activity_title: string;
  description: string;
  estimated_cost: number;
  activity_type: string;
  reason_for_suggestion?: string | null;
  created_at: string;
  vote_count: number;
  support_votes: number;
  skip_votes: number;
  user_vote: number | null;
}

export interface CollaborationInviteRequest {
  email: string;
  role: 'viewer' | 'editor';
}

export interface CollaborationExpenseRequest {
  description: string;
  amount: number;
  split_with: number[];
}

export interface CollaborationCommentRequest {
  message: string;
  itinerary_day_id?: number;
}

export interface ActivitySuggestionRequest {
  activity_title: string;
  description: string;
  estimated_cost: number;
  activity_type: string;
  itinerary_day_id: number;
}

export type PackingCategory =
  | 'clothing'
  | 'toiletries'
  | 'documents'
  | 'electronics'
  | 'accessories'
  | 'health'
  | 'weather'
  | 'other';

export interface PackingSuggestionItem {
  item_name: string;
  category: PackingCategory;
  reason: string;
}

export interface PackingAssistantResult {
  items: PackingSuggestionItem[];
  recommendations: string[];
  weather_summary?: string;
  season?: string;
  destination?: string;
  trip_duration_days?: number;
  travelers?: number;
  preferences_summary?: string;
}

// Admin dashboard types
export interface PopularDestination {
  destination: string;
  count: number;
}

export interface MonthlyMetric {
  period: string; // YYYY-MM
  trips_count: number;
  ai_requests: number;
  ai_cost: number;
}

export interface ErrorLog {
  id: number;
  level: string;
  message: string;
  metadata?: string | null;
  request_path?: string | null;
  user_id?: number | null;
  created_at: string;
}

export interface AdminOverview {
  active_users: number;
  total_trips: number;
  ai_requests: number;
  ai_cost_total: number;
  popular_destinations: PopularDestination[];
  monthly_metrics: MonthlyMetric[];
  recent_errors: ErrorLog[];
}
