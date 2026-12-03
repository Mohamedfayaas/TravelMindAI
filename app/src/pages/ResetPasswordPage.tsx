import { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { authAPI } from '@/services/api';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';

export default function ResetPasswordPage() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token') ?? '';
  const [password, setPassword] = useState('');
  const [confirmation, setConfirmation] = useState('');
  const [message, setMessage] = useState('');
  const [completed, setCompleted] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!token) {
      setMessage('This reset link is missing its token. Request another link.');
      return;
    }
    if (password.length < 8) {
      setMessage('Password must be at least 8 characters.');
      return;
    }
    if (password !== confirmation) {
      setMessage('Passwords do not match.');
      return;
    }
    setIsSubmitting(true);
    setMessage('');
    try {
      const response = await authAPI.confirmPasswordReset(token, password);
      setMessage(response.message);
      setCompleted(true);
    } catch {
      setMessage('This reset link is invalid or expired. Request another link.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <main className="min-h-screen flex items-center justify-center bg-slate-50 px-4">
      <section className="w-full max-w-md space-y-5 rounded-2xl border bg-white p-8 shadow-sm">
        <h1 className="text-2xl font-bold text-slate-900">Choose a new password</h1>
        {!completed && (
          <form onSubmit={submit} className="space-y-4">
            <label htmlFor="new-password" className="block text-sm font-medium">New password</label>
            <Input
              id="new-password"
              type="password"
              autoComplete="new-password"
              minLength={8}
              required
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
            <label htmlFor="confirm-new-password" className="block text-sm font-medium">
              Confirm new password
            </label>
            <Input
              id="confirm-new-password"
              type="password"
              autoComplete="new-password"
              minLength={8}
              required
              value={confirmation}
              onChange={(event) => setConfirmation(event.target.value)}
            />
            <Button type="submit" className="w-full" disabled={isSubmitting}>
              {isSubmitting ? 'Updating...' : 'Update password'}
            </Button>
          </form>
        )}
        {message && <p role="status" className="text-sm text-slate-600">{message}</p>}
        {completed ? (
          <Link className="text-sm text-teal-700 underline" to="/login">Continue to sign in</Link>
        ) : (
          <Link className="text-sm text-teal-700 underline" to="/forgot-password">
            Request another reset link
          </Link>
        )}
      </section>
    </main>
  );
}
