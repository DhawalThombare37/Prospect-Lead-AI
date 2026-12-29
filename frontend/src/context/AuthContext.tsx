import React, { createContext, useContext, useEffect, useState } from 'react';
import { authClient } from '../auth';

export interface AuthUser {
  id: string;
  email: string;
  name?: string;
}

interface AuthContextValue {
  user: AuthUser | null;
  loading: boolean;
  authError: string | null;
  clearAuthError: () => void;
  login: (email: string, password: string) => Promise<void>;
  loginWithGoogle: () => Promise<void>;
  register: (name: string, email: string, password: string) => Promise<boolean>;
  verifyEmail: (email: string, code: string) => Promise<void>;
  resendVerification: (email: string) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function getAuthErrorMessage(error: unknown, fallback: string): string {
  if (error instanceof Error && error.message) return error.message;
  if (
    typeof error === 'object' &&
    error !== null &&
    'message' in error &&
    typeof error.message === 'string'
  ) {
    return error.message;
  }
  return fallback;
}

function toAuthUser(user: { id: string; email: string; name?: string | null }): AuthUser {
  return { id: user.id, email: user.email, name: user.name ?? undefined };
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loading, setLoading] = useState(true);
  const [authError, setAuthError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    localStorage.removeItem('leadgen_access_token');
    localStorage.removeItem('leadgen_refresh_token');

    authClient
      .getSession()
      .then(({ data, error }) => {
        if (error) throw error;
        if (active && data?.user) setUser(toAuthUser(data.user));
      })
      .catch((error: unknown) => {
        if (active) {
          setAuthError(
            getAuthErrorMessage(error, 'Could not restore your sign-in session.')
          );
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const clearAuthError = () => setAuthError(null);

  const login = async (email: string, password: string) => {
    const { data, error } = await authClient.signIn.email({ email, password });
    if (error) throw error;

    const sessionResult = await authClient.getSession();
    if (sessionResult.error) throw sessionResult.error;
    const signedInUser = sessionResult.data?.user ?? data?.user;
    if (!signedInUser) throw new Error('Sign-in succeeded without an active session.');

    setAuthError(null);
    setUser(toAuthUser(signedInUser));
  };

  const loginWithGoogle = async () => {
    const { error } = await authClient.signIn.social({
      provider: 'google',
      callbackURL: window.location.origin,
    });
    if (error) throw error;
    setAuthError(null);
  };

  const register = async (name: string, email: string, password: string) => {
    const { data, error } = await authClient.signUp.email({ name, email, password });
    if (error) throw error;
    setAuthError(null);

    if (data?.user?.emailVerified) {
      const sessionResult = await authClient.getSession();
      if (sessionResult.error) throw sessionResult.error;
      const signedUpUser = sessionResult.data?.user ?? data.user;
      setUser(toAuthUser(signedUpUser));
      return true;
    }
    return false;
  };

  const verifyEmail = async (email: string, code: string) => {
    const { error } = await authClient.emailOtp.verifyEmail({ email, otp: code });
    if (error) throw error;

    const sessionResult = await authClient.getSession();
    if (sessionResult.error) throw sessionResult.error;
    if (!sessionResult.data?.user) {
      throw new Error('Email verified. Please sign in to continue.');
    }
    setAuthError(null);
    setUser(toAuthUser(sessionResult.data.user));
  };

  const resendVerification = async (email: string) => {
    const { error } = await authClient.sendVerificationEmail({
      email,
      callbackURL: `${window.location.origin}/register`,
    });
    if (error) throw error;
    setAuthError(null);
  };

  const logout = async () => {
    try {
      const { error } = await authClient.signOut();
      if (error) throw error;
      setUser(null);
      setAuthError(null);
    } catch (error: unknown) {
      setAuthError(getAuthErrorMessage(error, 'Could not sign out. Please try again.'));
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        authError,
        clearAuthError,
        login,
        loginWithGoogle,
        register,
        verifyEmail,
        resendVerification,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
