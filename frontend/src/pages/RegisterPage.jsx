import { useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { motion } from 'motion/react';
import { CheckCircle2, Eye, EyeOff, UserPlus } from 'lucide-react';
import ErrorMessage from '../components/ErrorMessage.jsx';
import LoadingSpinner from '../components/LoadingSpinner.jsx';
import { EDITORIAL_EASE } from '../components/MotionPrimitives.jsx';
import Navbar from '../components/Navbar.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { extractApiError } from '../services/api.js';

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default function RegisterPage() {
  const { register, loading } = useAuth();
  const navigate = useNavigate();
  const redirectTimerRef = useRef(null);

  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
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

    const trimmedName = name.trim();
    const trimmedEmail = email.trim().toLowerCase();

    if (trimmedName.length < 2) {
      setFormError('Full name must be at least 2 characters.');
      return;
    }
    if (!EMAIL_REGEX.test(trimmedEmail)) {
      setFormError('Please enter a valid email address.');
      return;
    }
    if (password.length < 8) {
      setFormError('Password must be at least 8 characters long.');
      return;
    }
    if (password !== confirmPassword) {
      setFormError('Passwords do not match.');
      return;
    }

    try {
      await register({
        name: trimmedName,
        email: trimmedEmail,
        password,
      });
      setSuccessMessage('Account created. Opening your investigation desk...');
      redirectTimerRef.current = setTimeout(() => {
        navigate('/dashboard', { replace: true });
      }, 220);
    } catch (err) {
      setFormError(
        extractApiError(err, 'Unable to create your account. Please try again.')
      );
    }
  };

  return (
    <div className="min-h-screen bg-[#F5F2EA] text-[#202522] dark:bg-[var(--rc-bg)] dark:text-[var(--rc-ink)] flex flex-col">
      <Navbar />

      <main className="flex-1 grid grid-cols-1 lg:grid-cols-12">
        <section className="lg:col-span-6 border-b lg:border-b-0 lg:border-r border-[#DEDCD3] bg-[#F5F2EA] dark:border-[var(--rc-border)] dark:bg-[var(--rc-bg)] px-6 sm:px-12 lg:px-16 py-12 lg:py-20 flex flex-col justify-between gap-10">
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.28, ease: EDITORIAL_EASE }}
            className="max-w-lg space-y-5"
          >
            <p className="font-mono text-[11px] tracking-[0.06em] text-[#245B49] dark:text-[var(--rc-accent)]">
              Create research workspace
            </p>
            <h1 className="font-serif text-4xl sm:text-5xl font-normal tracking-[-0.02em] text-[#202522] dark:text-[var(--rc-ink)] leading-[1.08] text-balance">
              Build your own archive of source-backed claim reports.
            </h1>
            <p className="text-[15.5px] text-[#777970] dark:text-[var(--rc-ink-secondary)] leading-relaxed">
              Every report you generate is saved privately to your account—complete with
              verified source URLs, evidence classifications, and explicit limitations.
            </p>
          </motion.div>

          <div className="max-w-lg editorial-grid-bg rounded-lg border border-[#DEDCD3] dark:border-[var(--rc-border)] p-4">
            <div className="rounded-md bg-[#FFFEFA] border border-[#DEDCD3] dark:bg-[var(--rc-surface)] dark:border-[var(--rc-border-strong)] dark:shadow-[var(--rc-shadow-card)] p-4 space-y-2.5">
              <p className="font-mono text-[11px] text-[#245B49] dark:text-[var(--rc-accent)]">
                What every dossier includes
              </p>
              <ul className="space-y-1.5 text-[13px] text-[#202522] dark:text-[var(--rc-ink-prose)]">
                <li>01 · Live search retrieval and duplicate URL removal</li>
                <li>02 · Supporting, contradicting, and contextual grouping</li>
                <li>03 · Explicit scope limitations on what snippets establish</li>
              </ul>
            </div>
          </div>
        </section>

        <section className="lg:col-span-6 bg-[#FFFEFA] dark:bg-[var(--rc-surface-band)] px-6 sm:px-12 lg:px-16 py-12 lg:py-16 flex items-center justify-center">
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.28, delay: 0.05, ease: EDITORIAL_EASE }}
            className="w-full max-w-[400px]"
          >
            <div className="mb-7">
              <p className="font-mono text-[11px] text-[#777970] dark:text-[var(--rc-ink-secondary)] mb-1.5">
                Get started
              </p>
              <h2 className="font-serif text-3xl font-normal text-[#202522] dark:text-[var(--rc-ink)]">
                Create your account
              </h2>
              <p className="text-[14px] text-[#777970] dark:text-[var(--rc-ink-secondary)] mt-1.5">
                Start investigating factual claims with structured source evidence.
              </p>
            </div>

            {formError ? (
              <div className="mb-5">
                <ErrorMessage
                  title="Registration error"
                  message={formError}
                  onDismiss={() => setFormError('')}
                />
              </div>
            ) : null}

            {successMessage ? (
              <div
                role="status"
                className="mb-5 rounded-md border border-[#B7D2BF] bg-[#DCE9DF] px-4 py-3 text-[13px] text-[#1D4A3B] flex items-center gap-2.5"
              >
                <CheckCircle2 className="w-4 h-4 shrink-0" aria-hidden="true" />
                <span>{successMessage}</span>
              </div>
            ) : null}

            <form onSubmit={handleSubmit} noValidate className="space-y-4">
              <div>
                <label
                  htmlFor="register-name"
                  className="block text-[13px] font-medium text-[#202522] dark:text-[var(--rc-ink)] mb-1.5"
                >
                  Full name
                </label>
                <input
                  id="register-name"
                  type="text"
                  autoComplete="name"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Ada Lovelace"
                  className="w-full rounded-md bg-[#F5F2EA]/50 border border-[#DEDCD3] focus:border-[#245B49] px-3.5 py-2.5 text-[14px] text-[#202522] placeholder:text-[#777970]/65 dark:bg-[var(--rc-recessed)] dark:border-[var(--rc-border)] dark:focus:border-[var(--rc-accent)] dark:text-[var(--rc-ink)] dark:placeholder:text-[var(--rc-ink-muted)] focus:outline-none transition-colors"
                />
              </div>

              <div>
                <label
                  htmlFor="register-email"
                  className="block text-[13px] font-medium text-[#202522] dark:text-[var(--rc-ink)] mb-1.5"
                >
                  Email address
                </label>
                <input
                  id="register-email"
                  type="email"
                  autoComplete="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  className="w-full rounded-md bg-[#F5F2EA]/50 border border-[#DEDCD3] focus:border-[#245B49] px-3.5 py-2.5 text-[14px] text-[#202522] placeholder:text-[#777970]/65 dark:bg-[var(--rc-recessed)] dark:border-[var(--rc-border)] dark:focus:border-[var(--rc-accent)] dark:text-[var(--rc-ink)] dark:placeholder:text-[var(--rc-ink-muted)] focus:outline-none transition-colors"
                />
              </div>

              <div>
                <label
                  htmlFor="register-password"
                  className="block text-[13px] font-medium text-[#202522] dark:text-[var(--rc-ink)] mb-1.5"
                >
                  Password
                </label>
                <div className="relative">
                  <input
                    id="register-password"
                    type={showPassword ? 'text' : 'password'}
                    autoComplete="new-password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="At least 8 characters"
                    className="w-full rounded-md bg-[#F5F2EA]/50 border border-[#DEDCD3] focus:border-[#245B49] pl-3.5 pr-10 py-2.5 text-[14px] text-[#202522] placeholder:text-[#777970]/65 dark:bg-[var(--rc-recessed)] dark:border-[var(--rc-border)] dark:focus:border-[var(--rc-accent)] dark:text-[var(--rc-ink)] dark:placeholder:text-[var(--rc-ink-muted)] focus:outline-none transition-colors"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((prev) => !prev)}
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                    className="absolute right-2 top-1/2 -translate-y-1/2 p-1.5 text-[#777970] hover:text-[#202522] dark:text-[var(--rc-ink-secondary)] dark:hover:text-[var(--rc-ink)] cursor-pointer"
                  >
                    {showPassword ? (
                      <EyeOff className="w-4 h-4" aria-hidden="true" />
                    ) : (
                      <Eye className="w-4 h-4" aria-hidden="true" />
                    )}
                  </button>
                </div>
              </div>

              <div>
                <label
                  htmlFor="register-confirm-password"
                  className="block text-[13px] font-medium text-[#202522] dark:text-[var(--rc-ink)] mb-1.5"
                >
                  Confirm password
                </label>
                <input
                  id="register-confirm-password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="new-password"
                  required
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  placeholder="Re-enter your password"
                  className="w-full rounded-md bg-[#F5F2EA]/50 border border-[#DEDCD3] focus:border-[#245B49] px-3.5 py-2.5 text-[14px] text-[#202522] placeholder:text-[#777970]/65 dark:bg-[var(--rc-recessed)] dark:border-[var(--rc-border)] dark:focus:border-[var(--rc-accent)] dark:text-[var(--rc-ink)] dark:placeholder:text-[var(--rc-ink-muted)] focus:outline-none transition-colors"
                />
              </div>

              <motion.button
                type="submit"
                whileTap={{ scale: 0.985 }}
                disabled={loading || Boolean(successMessage)}
                className="w-full inline-flex items-center justify-center gap-2 rounded-md bg-[#245B49] hover:bg-[#1B4739] disabled:opacity-60 disabled:cursor-not-allowed px-4 py-2.5 text-[14px] font-semibold text-[#FFFEFA] dark:bg-[var(--rc-cta-bg)] dark:hover:bg-[var(--rc-cta-hover)] dark:text-[var(--rc-cta-ink)] dark:shadow-[var(--rc-shadow-cta)] transition-colors cursor-pointer mt-2"
              >
                {loading ? (
                  <LoadingSpinner label="Creating account..." size="sm" />
                ) : (
                  <>
                    <UserPlus className="w-4 h-4" aria-hidden="true" />
                    <span>Get started</span>
                  </>
                )}
              </motion.button>
              <p className="text-[11.5px] text-[#777970] dark:text-[var(--rc-ink-secondary)] leading-relaxed text-center pt-1">
                We store only your name, email, hashed password, and saved dossiers. Submitted claims are sent to external search and AI providers for analysis; you can delete reports or your account anytime.
              </p>
            </form>

            <p className="mt-7 pt-5 border-t border-[#DEDCD3] dark:border-[var(--rc-border)] text-[13px] text-[#777970] dark:text-[var(--rc-ink-secondary)] text-center">
              Already have an account?{' '}
              <Link
                to="/login"
                className="text-[#245B49] hover:text-[#1B4739] dark:text-[var(--rc-accent)] dark:hover:text-[var(--rc-accent-hover)] font-semibold underline decoration-[#245B49]/35 dark:decoration-[var(--rc-accent)]/40 underline-offset-4 transition-colors"
              >
                Login
              </Link>
            </p>
          </motion.div>
        </section>
      </main>
    </div>
  );
}
