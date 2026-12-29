import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { GoogleAuthButton } from '../components/GoogleAuthButton';
import { AuthShell } from '../components/AuthShell';
import { getAuthErrorMessage, useAuth } from '../context/AuthContext';

export function LoginPage() {
  const { login, loginWithGoogle, authError, clearAuthError } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [googleLoading, setGoogleLoading] = useState(false);

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setLoading(true);
    setError(null);
    clearAuthError();
    try {
      await login(email.trim(), password);
      navigate('/');
    } catch (reason: unknown) {
      setError(getAuthErrorMessage(reason, 'Could not sign in. Please try again.'));
    } finally {
      setLoading(false);
    }
  };

  const handleGoogleLogin = async () => {
    setGoogleLoading(true);
    setError(null);
    clearAuthError();
    try {
      await loginWithGoogle();
    } catch (reason: unknown) {
      setError(getAuthErrorMessage(reason, 'Could not continue with Google.'));
    } finally {
      setGoogleLoading(false);
    }
  };

  return (
    <AuthShell
      eyebrow="Your workspace"
      heading="Welcome back."
      description="Sign in to review your leads and pick up where your research left off."
    >
      <form onSubmit={handleSubmit} className="space-y-5">
        <label className="block">
          <span className="text-sm font-medium text-slate-700">Email address</span>
          <input
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            placeholder="you@company.com"
            className="form-control mt-2"
          />
        </label>

        <label className="block">
          <span className="text-sm font-medium text-slate-700">Password</span>
          <input
            type="password"
            autoComplete="current-password"
            required
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            placeholder="Enter your password"
            className="form-control mt-2"
          />
        </label>

        {(error || authError) && (
          <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
            {error || authError}
          </p>
        )}

        <button
          type="submit"
          disabled={loading}
          className="primary-button w-full"
        >
          {loading ? 'Signing in...' : 'Sign in'}
        </button>
      </form>

      <GoogleAuthButton loading={googleLoading} onClick={() => void handleGoogleLogin()} />

      <p className="mt-6 text-center text-sm text-slate-500">
        New to LeadGen AI?{' '}
        <Link to="/register" className="font-semibold text-indigo-700 hover:text-indigo-800">
          Create an account
        </Link>
      </p>
    </AuthShell>
  );
}
