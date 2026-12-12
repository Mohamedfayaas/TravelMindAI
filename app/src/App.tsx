import { lazy, Suspense } from 'react';
import { Routes, Route } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import { AuthProvider } from '@/context/AuthContext';
import { Navbar } from '@/components/Navbar';
import { ProtectedRoute } from '@/components/ProtectedRoute';
import { TripReminderManager } from '@/components/TripReminderManager';
import './App.css';

const LandingPage = lazy(() => import('@/pages/LandingPage'));
const LoginPage = lazy(() => import('@/pages/LoginPage'));
const SignupPage = lazy(() => import('@/pages/SignupPage'));
const VerifyEmailPage = lazy(() => import('@/pages/VerifyEmailPage'));
const ForgotPasswordPage = lazy(() => import('@/pages/ForgotPasswordPage'));
const ResetPasswordPage = lazy(() => import('@/pages/ResetPasswordPage'));
const RestoreAccountPage = lazy(() => import('@/pages/RestoreAccountPage'));
const DashboardPage = lazy(() => import('@/pages/DashboardPage'));
const TripPlannerPage = lazy(() => import('@/pages/TripPlannerPage'));
const ItineraryPage = lazy(() => import('@/pages/ItineraryPage'));
const OfflineTripPage = lazy(() => import('@/pages/OfflineTripPage'));
const PackingAssistantPage = lazy(() => import('@/pages/PackingAssistantPage'));
const PreferencesPage = lazy(() => import('@/pages/PreferencesPage'));
const AdminDashboardPage = lazy(() => import('@/pages/AdminDashboardPage'));
const RealtimePage = lazy(() => import('@/pages/RealtimePage'));
const BudgetPage = lazy(() => import('@/pages/BudgetPage'));
const PublicTripPage = lazy(async () => {
  const module = await import('@/pages/PublicTripPage');
  return { default: module.PublicTripPage };
});

function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <Navbar />
      <main className="min-h-[calc(100vh-4rem)] bg-slate-50/50">{children}</main>
    </>
  );
}

function App() {
  return (
    <AuthProvider>
      <TripReminderManager />
      <Toaster
        position="top-right"
        toastOptions={{
          duration: 4000,
          style: {
            background: '#fff',
            border: '1px solid #e2e8f0',
            borderRadius: '12px',
            padding: '12px 16px',
            boxShadow: '0 10px 40px -10px rgba(0,0,0,0.1)',
          },
          success: {
            iconTheme: {
              primary: '#0d9488',
              secondary: '#fff',
            },
          },
          error: {
            iconTheme: {
              primary: '#ef4444',
              secondary: '#fff',
            },
          },
        }}
      />
      <Suspense fallback={<div className="p-6" role="status">Loading page...</div>}>
      <Routes>
        {/* Public Routes */}
        <Route path="/" element={<LandingPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/signup" element={<SignupPage />} />
        <Route path="/verify-email" element={<VerifyEmailPage />} />
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />
        <Route path="/reset-password" element={<ResetPasswordPage />} />
        <Route path="/restore-account" element={<RestoreAccountPage />} />
        <Route path="/shared/:token" element={<PublicTripPage />} />

        {/* Protected Routes */}
        <Route
          path="/dashboard"
          element={
            <ProtectedRoute>
              <AppLayout>
                <DashboardPage />
              </AppLayout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/plan"
          element={
            <ProtectedRoute>
              <AppLayout>
                <TripPlannerPage />
              </AppLayout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/trip/:id"
          element={
            <ProtectedRoute>
              <AppLayout>
                <ItineraryPage />
              </AppLayout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/offline-trip/:id"
          element={
            <ProtectedRoute>
              <AppLayout>
                <OfflineTripPage />
              </AppLayout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/trip/:id/packing-assistant"
          element={
            <ProtectedRoute>
              <AppLayout>
                <PackingAssistantPage />
              </AppLayout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/preferences"
          element={
            <ProtectedRoute>
              <AppLayout>
                <PreferencesPage />
              </AppLayout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin"
          element={
            <ProtectedRoute>
              <AppLayout>
                <AdminDashboardPage />
              </AppLayout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/realtime"
          element={
            <ProtectedRoute>
              <AppLayout>
                <RealtimePage />
              </AppLayout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/budget/:tripId"
          element={
            <ProtectedRoute>
              <AppLayout>
                <BudgetPage />
              </AppLayout>
            </ProtectedRoute>
          }
        />
      </Routes>
      </Suspense>
    </AuthProvider>
  );
}

export default App;
