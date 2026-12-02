import { useEffect, useRef, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { motion } from 'motion/react';
import { CheckCircle2, Eye, EyeOff, LogIn } from 'lucide-react';
import ErrorMessage from '../components/ErrorMessage.jsx';
import LoadingSpinner from '../components/LoadingSpinner.jsx';
import { EDITORIAL_EASE } from '../components/MotionPrimitives.jsx';
import Navbar from '../components/Navbar.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { extractApiError } from '../services/api.js';

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default function LoginPage() {
  const { login, loading } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const redirectTarget = location.state?.from?.pathname || '/dashboard';
  const redirectTimerRef = useRef(null);

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [formError, setFormError] = useState('');
  const [successMessage, setSuccessMessage] = useState('');

  useEffect(() => {
    return () => {
      if (redirectTimerRef.current) {
        clearTimeout(redirectTimerRef.current);
      }
    };
  }, []);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setFormError('');
    setSuccessMessage('');

    const trimmedEmail = email.trim().toLowerCase();
    if (!EMAIL_REGEX.test(trimmedEmail)) {
      setFormError('Please enter a valid email address.');
      return;
    }
    if (!password) {
      setFormError('Please enter your password.');
      return;
    }

    try {
      await login({ email: trimmedEmail, password });
      setSuccessMessage('Signed in. Opening your investigation desk...');
      redirectTimerRef.current = setTimeout(() => {
        navigate(redirectTarget, { replace: true });
      }, 220);
    } catch (err) {
      setFormError(
        extractApiError(err, 'Unable to sign in. Check your email and password.')
      );
    }
  };

  return (
    <div className="min-h-screen bg-[var(--rc-bg)] text-[var(--rc-ink)] flex flex-col">
      <Navbar />

      <main className="flex-1 grid grid-cols-1 lg:grid-cols-12">
        <section className="lg:col-span-6 border-b lg:border-b-0 lg:border-r border-[var(--rc-border)] bg-[var(--rc-bg)] px-6 sm:px-12 lg:px-16 py-12 lg:py-20 flex flex-col justify-between gap-10">
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.28, ease: EDITORIAL_EASE }}
            className="max-w-lg space-y-5"
          >
            <p className="font-mono text-[11px] tracking-[0.06em] text-[var(--rc-accent)]">
              Member archive access
            </p>
            <h1 className="font-serif text-4xl sm:text-5xl font-normal tracking-[-0.02em] text-[var(--rc-ink)] leading-[1.08] text-balance">
              Examine the record before sharing the conclusion.
            </h1>
            <p className="text-[15.5px] text-[var(--rc-ink-secondary)] leading-relaxed">
              Sign in to return to your private investigation desk, revisit saved reports,
              and compare supporting and contradicting sources across past inquiries.
            </p>
          </motion.div>

          <div className="max-w-lg editorial-grid-bg rounded-lg border border-[var(--rc-border)] p-4">
            <div className="rounded-md bg-[var(--rc-surface)] border border-[var(--rc-border)] dark:border-[var(--rc-border-strong)] shadow-[var(--rc-shadow-card)] p-4 space-y-3">
              <div className="flex items-center justify-between text-[11px] font-mono text-[var(--rc-ink-secondary)]">
                <span>DOSSIER INTEGRITY STANDARD</span>
                <span className="text-[var(--rc-accent)]">Verified citations</span>
              </div>
              <div className="grid grid-cols-3 gap-2 font-mono text-[11px]">
                <div className="px-2.5 py-1.5 rounded bg-[var(--rc-support-bg)] text-[var(--rc-support-ink)]">
                  Supporting
                </div>
                <div className="px-2.5 py-1.5 rounded bg-[var(--rc-contradict-bg)] text-[var(--rc-contradict-ink)]">
                  Contradicting
                </div>
                <div className="px-2.5 py-1.5 rounded bg-[var(--rc-context-bg)] text-[var(--rc-context-ink)]">
                  Contextual
                </div>
              </div>
              <p className="text-[12.5px] text-[var(--rc-ink-secondary)] leading-relaxed">
                Your authentication token stays strictly in memory for the active browser
                session.
              </p>
            </div>
          </div>
        </section>

        <section className="lg:col-span-6 bg-[var(--rc-surface-band)] px-6 sm:px-12 lg:px-16 py-12 lg:py-20 flex items-center justify-center">
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.28, delay: 0.05, ease: EDITORIAL_EASE }}
            className="w-full max-w-[400px]"
          >
            <div className="mb-6">
              <p className="font-mono text-[11px] text-[var(--rc-ink-secondary)] mb-1.5">
                Sign in
              </p>
              <h2 className="font-serif text-3xl font-normal text-[var(--rc-ink)]">
                Welcome back
              </h2>
              <p className="text-[14px] text-[var(--rc-ink-secondary)] mt-1.5">
                Enter your email and password to open your dashboard.
              </p>
            </div>

            {formError ? (
              <div className="mb-5">
                <ErrorMessage
                  title="Sign-in failed"
                  message={formError}
                  onDismiss={() => setFormError('')}
                />
              </div>
            ) : null}

            {successMessage ? (
              <div
                role="status"
                className="mb-5 rounded-md border border-[var(--rc-support-border)] bg-[var(--rc-support-bg)] text-[var(--rc-support-ink)] px-4 py-3 text-[13px] flex items-center gap-2.5"
              >
                <CheckCircle2 className="w-4 h-4 shrink-0" aria-hidden="true" />
                <span>{successMessage}</span>
              </div>
            ) : null}

            <form onSubmit={handleSubmit} noValidate className="space-y-4">
              <div>
                <label
                  htmlFor="login-email"
                  className="block text-[13px] font-medium text-[var(--rc-ink)] mb-1.5"
                >
                  Email address
                </label>
                <input
                  id="login-email"
                  type="email"
                  autoComplete="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  className="w-full rounded-md bg-[var(--rc-input-bg)] border border-[var(--rc-border)] focus:border-[var(--rc-accent)] px-3.5 py-2.5 text-[14px] text-[var(--rc-ink)] placeholder:text-[var(--rc-placeholder)] focus:outline-none transition-colors"
                />
              </div>

              <div>
                <label
                  htmlFor="login-password"
                  className="block text-[13px] font-medium text-[var(--rc-ink)] mb-1.5"
                >
                  Password
                </label>
                <div className="relative">
                  <input
                    id="login-password"
                    type={showPassword ? 'text' : 'password'}
                    autoComplete="current-password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter your password"
                    className="w-full rounded-md bg-[var(--rc-input-bg)] border border-[var(--rc-border)] focus:border-[var(--rc-accent)] pl-3.5 pr-10 py-2.5 text-[14px] text-[var(--rc-ink)] placeholder:text-[var(--rc-placeholder)] focus:outline-none transition-colors"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((prev) => !prev)}
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                    className="absolute right-2 top-1/2 -translate-y-1/2 p-1.5 text-[var(--rc-ink-secondary)] hover:text-[var(--rc-ink)] cursor-pointer"
                  >
                    {showPassword ? (
                      <EyeOff className="w-4 h-4" aria-hidden="true" />
                    ) : (
                      <Eye className="w-4 h-4" aria-hidden="true" />
                    )}
                  </button>
                </div>
              </div>

              <motion.button
                type="submit"
                whileTap={{ scale: 0.985 }}
                disabled={loading || Boolean(successMessage)}
                className="w-full inline-flex items-center justify-center gap-2 rounded-md bg-[var(--rc-cta-bg)] hover:bg-[var(--rc-cta-hover)] disabled:opacity-60 disabled:cursor-not-allowed px-4 py-2.5 text-[14px] font-semibold text-[var(--rc-cta-ink)] shadow-[var(--rc-shadow-cta)] transition-colors cursor-pointer mt-2"
              >
                {loading ? (
                  <LoadingSpinner label="Signing in..." size="sm" />
                ) : (
                  <>
                    <LogIn className="w-4 h-4" aria-hidden="true" />
                    <span>Login</span>
                  </>
                )}
              </motion.button>
            </form>

            <p className="mt-7 pt-5 border-t border-[var(--rc-border)] text-[13px] text-[var(--rc-ink-secondary)] text-center">
              New to RealityCheck?{' '}
              <Link
                to="/register"
                className="text-[var(--rc-accent)] hover:text-[var(--rc-accent-hover)] font-semibold underline decoration-[var(--rc-border-strong)] underline-offset-4 transition-colors"
              >
                Create an account
              </Link>
            </p>
          </motion.div>
        </section>
      </main>
    </div>
  );
}
