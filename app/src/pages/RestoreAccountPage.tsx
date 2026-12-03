import { useEffect, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { authAPI } from '@/services/api';
import { Button } from '@/components/ui/button';
import { Spinner } from '@/components/ui/spinner';

type RestoreStatus = 'restoring' | 'restored' | 'error';

export default function RestoreAccountPage() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token');
  const [status, setStatus] = useState<RestoreStatus>(token ? 'restoring' : 'error');
  const [message, setMessage] = useState(
    token ? 'Restoring your account…' : 'This account recovery link is missing its token.',
  );
  const started = useRef(false);

  useEffect(() => {
    if (!token || started.current) return;
    started.current = true;
    void authAPI.restoreAccount(token)
      .then((response) => {
        setStatus('restored');
        setMessage(response.message);
      })
      .catch(() => {
        setStatus('error');
        setMessage('This recovery link is invalid or has expired. If the 30-day recovery period has not ended, contact support.');
      });
  }, [token]);

  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-50 px-4">
      <section className="w-full max-w-md space-y-5 rounded-2xl border bg-white p-8 shadow-sm">
        <h1 className="text-2xl font-bold text-slate-900">
          {status === 'restored' ? 'Account restored' : 'Restore your account'}
        </h1>
        <p role={status === 'error' ? 'alert' : 'status'} className="text-slate-600">
          {message}
        </p>
        {status === 'restoring' && <Spinner className="h-5 w-5" />}
        {status === 'restored' && (
          <Button asChild className="w-full">
            <Link to="/login">Continue to sign in</Link>
          </Button>
        )}
        {status === 'error' && (
          <Button asChild variant="outline" className="w-full">
            <Link to="/login">Return to sign in</Link>
          </Button>
        )}
      </section>
    </main>
  );
}
