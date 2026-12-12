import { useEffect, useRef, useState } from 'react';
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import { authAPI } from '@/services/api';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';

interface VerifyLocationState {
  debugActionUrl?: string | null;
}

export default function VerifyEmailPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const location = useLocation();
  const token = searchParams.get('token');
  const [email, setEmail] = useState(searchParams.get('email') ?? '');
  const [status, setStatus] = useState<'pending' | 'verified' | 'error'>('pending');
  const [message, setMessage] = useState('Check your inbox for the verification link.');
  const [debugActionUrl, setDebugActionUrl] = useState(
    (location.state as VerifyLocationState | null)?.debugActionUrl ?? null
  );
  const [isSending, setIsSending] = useState(false);
  const started = useRef(false);

  useEffect(() => {
    if (!token || started.current) return;
    started.current = true;
    authAPI.verifyEmail(token)
      .then((response) => {
        setStatus('verified');
        setMessage(response.message);
        navigate(`/verify-email?email=${encodeURIComponent(email)}`, { replace: true });
      })
      .catch(() => {
        setStatus('error');
        setMessage('This verification link is invalid or expired. Request a new one below.');
      });
  }, [token, email, navigate]);

  const resend = async (event: React.FormEvent) => {
    event.preventDefault();
    setIsSending(true);
    setMessage('');
    try {
      const response = await authAPI.resendVerification(email);
      setMessage(response.message);
      setDebugActionUrl(response.debug_action_url ?? null);
    } catch {
      setMessage('Could not send the verification link. Please try again.');
    } finally {
      setIsSending(false);
    }
  };

  return (
    <main className="min-h-screen flex items-center justify-center bg-slate-50 px-4">
      <section className="w-full max-w-md space-y-5 rounded-2xl border bg-white p-8 shadow-sm">
        <h1 className="text-2xl font-bold text-slate-900">
          {status === 'verified' ? 'Email verified' : 'Verify your email'}
        </h1>
        <p className="text-slate-600">{message}</p>
        {status === 'verified' ? (
          <Button asChild className="w-full">
            <Link to="/login">Continue to sign in</Link>
          </Button>
        ) : (
          <form onSubmit={resend} className="space-y-3">
            <label htmlFor="verification-email" className="block text-sm font-medium">
              Email address
            </label>
            <Input
              id="verification-email"
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
            />
            <Button type="submit" className="w-full" disabled={isSending}>
              {isSending ? 'Sending...' : 'Resend verification link'}
            </Button>
          </form>
        )}
        {debugActionUrl && status !== 'verified' && (
          <p className="text-sm">
            Development verification link:{' '}
            <a className="text-teal-700 underline" href={debugActionUrl}>
              Verify email
            </a>
          </p>
        )}
        <p className="text-sm text-slate-600">
          <Link className="text-teal-700 underline" to="/login">Return to sign in</Link>
        </p>
      </section>
    </main>
  );
}
