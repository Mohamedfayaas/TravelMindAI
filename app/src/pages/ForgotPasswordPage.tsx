import { useState } from 'react';
import { Link } from 'react-router-dom';
import { authAPI } from '@/services/api';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState('');
  const [message, setMessage] = useState('');
  const [debugActionUrl, setDebugActionUrl] = useState<string | null>(null);
  const [isSending, setIsSending] = useState(false);

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setIsSending(true);
    setMessage('');
    setDebugActionUrl(null);
    try {
      const response = await authAPI.requestPasswordReset(email);
      setMessage(response.message);
      setDebugActionUrl(response.debug_action_url ?? null);
    } catch {
      setMessage('Could not process the request. Please try again.');
    } finally {
      setIsSending(false);
    }
  };

  return (
    <main className="min-h-screen flex items-center justify-center bg-slate-50 px-4">
      <section className="w-full max-w-md space-y-5 rounded-2xl border bg-white p-8 shadow-sm">
        <h1 className="text-2xl font-bold text-slate-900">Reset your password</h1>
        <p className="text-slate-600">
          Enter your email address and, if an account exists, we will send a reset link.
        </p>
        <form onSubmit={submit} className="space-y-4">
          <label htmlFor="reset-email" className="block text-sm font-medium">Email address</label>
          <Input
            id="reset-email"
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />
          <Button type="submit" className="w-full" disabled={isSending}>
            {isSending ? 'Sending...' : 'Send reset link'}
          </Button>
        </form>
        {message && <p role="status" className="text-sm text-slate-600">{message}</p>}
        {debugActionUrl && (
          <p className="text-sm">
            Development link:{' '}
            <a className="text-teal-700 underline" href={debugActionUrl}>Reset password</a>
          </p>
        )}
        <Link className="text-sm text-teal-700 underline" to="/login">Return to sign in</Link>
      </section>
    </main>
  );
}
