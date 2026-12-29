import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { GoogleAuthButton } from '../components/GoogleAuthButton';
import { AuthShell } from '../components/AuthShell';
import { getAuthErrorMessage, useAuth } from '../context/AuthContext';

export function RegisterPage() {
  const {
    register,
    verifyEmail,
    resendVerification,
    loginWithGoogle,
    authError,
    clearAuthError,
  } = useAuth();
  const navigate = useNavigate();
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [verificationCode, setVerificationCode] = useState('');
  const [verificationStep, setVerificationStep] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [googleLoading, setGoogleLoading] = useState(false);

  const handleSignUp = async (event: React.FormEvent) => {
    event.preventDefault();
    setLoading(true);
    setError(null);
    setMessage(null);
    clearAuthError();
    try {
      const verified = await register(name.trim(), email.trim(), password);
      if (verified) {
        navigate('/');
      } else {
        setVerificationStep(true);
        setMessage(`We sent a verification code to ${email.trim()}.`);
      }
    } catch (reason: unknown) {
      setError(getAuthErrorMessage(reason, 'Could not create your account.'));
    } finally {
      setLoading(false);
    }
  };

  const handleGoogleSignup = async () => {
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

  const handleVerify = async (event: React.FormEvent) => {
    event.preventDefault();
    setLoading(true);
    setError(null);
    clearAuthError();
    try {
      await verifyEmail(email.trim(), verificationCode.trim());
      navigate('/');
    } catch (reason: unknown) {
      setError(getAuthErrorMessage(reason, 'That verification code could not be confirmed.'));
    } finally {
      setLoading(false);
    }
  };

  const handleResend = async () => {
    setLoading(true);
    setError(null);
    setMessage(null);
    try {
      await resendVerification(email.trim());
      setMessage(`A new verification code was sent to ${email.trim()}.`);
    } catch (reason: unknown) {
      setError(getAuthErrorMessage(reason, 'Could not resend the verification code.'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthShell
      eyebrow={verificationStep ? 'One last step' : 'Get started'}
      heading={verificationStep ? 'Verify your email.' : 'Create your account.'}
      description={
        verificationStep
          ? `Enter the six-digit code sent to ${email}.`
          : 'Use the same email as your existing account to keep its saved leads and settings.'
      }
    >
      {verificationStep ? (
        <form onSubmit={handleVerify} className="space-y-5">
          <label className="block">
            <span className="text-sm font-medium text-slate-700">Verification code</span>
            <input
              type="text"
              inputMode="numeric"
              autoComplete="one-time-code"
              required
              minLength={6}
              maxLength={6}
              pattern="[0-9]{6}"
              value={verificationCode}
              onChange={(event) => setVerificationCode(event.target.value)}
              placeholder="000000"
              className="form-control mt-2 text-center font-mono text-lg tracking-[0.45em]"
            />
          </label>
          <p className="text-xs leading-5 text-slate-500">
            Verification protects your account and any saved lead history linked to this email.
          </p>
          {(error || authError) && (
            <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
              {error || authError}
            </p>
          )}
          {message && <p role="status" className="text-sm text-emerald-700">{message}</p>}
          <button type="submit" disabled={loading} className="primary-button w-full">
            {loading ? 'Verifying...' : 'Verify email'}
          </button>
          <button
            type="button"
            disabled={loading}
            onClick={() => void handleResend()}
            className="w-full py-2 text-sm font-semibold text-indigo-700 hover:text-indigo-800 disabled:opacity-50"
          >
            Resend code
          </button>
          <button
            type="button"
            disabled={loading}
            onClick={() => {
              setVerificationStep(false);
              setVerificationCode('');
              setError(null);
              setMessage(null);
            }}
            className="w-full text-sm text-slate-500 hover:text-slate-700"
          >
            Use a different email
          </button>
        </form>
      ) : (
        <form onSubmit={handleSignUp} className="space-y-5">
          <label className="block">
            <span className="text-sm font-medium text-slate-700">Your name</span>
            <input
              type="text"
              autoComplete="name"
              required
              value={name}
              onChange={(event) => setName(event.target.value)}
              placeholder="Alex Morgan"
              className="form-control mt-2"
            />
          </label>
          <label className="block">
            <span className="text-sm font-medium text-slate-700">Work email</span>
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
              autoComplete="new-password"
              required
              minLength={8}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="At least 8 characters"
              className="form-control mt-2"
            />
          </label>
          {(error || authError) && (
            <p role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
              {error || authError}
            </p>
          )}
          <button type="submit" disabled={loading} className="primary-button w-full">
            {loading ? 'Creating account...' : 'Create account'}
          </button>
        </form>
      )}

      {!verificationStep && (
        <>
          <GoogleAuthButton
            loading={googleLoading}
            onClick={() => void handleGoogleSignup()}
          />
          <p className="mt-3 text-center text-xs leading-5 text-slate-500">
            Email and password sign-up verifies once. Google sign-in does not need an extra code.
          </p>
        </>
      )}

      <p className="mt-6 text-center text-sm text-slate-500">
        Already have an account?{' '}
        <Link to="/login" className="font-semibold text-indigo-700 hover:text-indigo-800">
          Sign in
        </Link>
      </p>
    </AuthShell>
  );
}
