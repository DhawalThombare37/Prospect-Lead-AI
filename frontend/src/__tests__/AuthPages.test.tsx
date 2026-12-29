import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { AuthProvider } from '../context/AuthContext';
import { LoginPage } from '../pages/LoginPage';
import { RegisterPage } from '../pages/RegisterPage';

const { authClientMock } = vi.hoisted(() => ({
  authClientMock: {
    getSession: vi.fn().mockResolvedValue({ data: { user: null }, error: null }),
    signIn: {
      email: vi.fn(),
      social: vi.fn().mockResolvedValue({ data: { url: 'https://google.test' }, error: null }),
    },
    signUp: { email: vi.fn() },
    emailOtp: { verifyEmail: vi.fn() },
    sendVerificationEmail: vi.fn(),
    signOut: vi.fn(),
  },
}));

vi.mock('../auth', () => ({ authClient: authClientMock }));

describe('Google authentication', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it.each([
    ['login', <LoginPage />],
    ['registration', <RegisterPage />],
  ])('starts Google sign-in from the %s page', async (_page, page) => {
    render(
      <MemoryRouter>
        <AuthProvider>{page}</AuthProvider>
      </MemoryRouter>
    );

    fireEvent.click(await screen.findByRole('button', { name: 'Continue with Google' }));

    await waitFor(() => {
      expect(authClientMock.signIn.social).toHaveBeenCalledWith({
        provider: 'google',
        callbackURL: window.location.origin,
      });
    });
  });
});
