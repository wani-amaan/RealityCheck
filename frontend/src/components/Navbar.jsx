import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { AnimatePresence, motion } from 'motion/react';
import { Menu, X } from 'lucide-react';
import { useAuth } from '../context/AuthContext.jsx';
import BrandMark from './BrandMark.jsx';
import { EDITORIAL_EASE } from './MotionPrimitives.jsx';
import ThemeToggle from './ThemeToggle.jsx';

export default function Navbar() {
  const { isAuthenticated, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const onLanding = location.pathname === '/';

  const handleLogout = () => {
    logout();
    setMobileMenuOpen(false);
    navigate('/', { replace: true });
  };

  const navLinkClass = (active) =>
    `relative py-1 text-[13px] font-medium transition-colors whitespace-nowrap shrink-0 ${
      active
        ? 'text-[var(--rc-ink)]'
        : 'text-[var(--rc-ink-secondary)] hover:text-[var(--rc-ink)]'
    }`;

  return (
    <header className="sticky top-0 z-30 border-b border-[var(--rc-border)] bg-[var(--rc-header-glass)] backdrop-blur-md">
      <div className="max-w-6xl mx-auto px-5 sm:px-8 h-16 flex items-center justify-between gap-8">
        <BrandMark to="/" onClick={() => setMobileMenuOpen(false)} />

        <nav
          aria-label="Primary navigation"
          className="hidden md:flex items-center gap-7"
        >
          {onLanding ? (
            <>
              <a href="#how-it-works" className={navLinkClass(false)}>
                How it works
              </a>
              <a href="#about" className={navLinkClass(false)}>
                About
              </a>
            </>
          ) : (
            <Link to="/" className={navLinkClass(location.pathname === '/')}>
              Home
            </Link>
          )}

          {isAuthenticated ? (
            <Link
              to="/dashboard"
              className={navLinkClass(location.pathname === '/dashboard')}
            >
              <span>Dashboard</span>
              {location.pathname === '/dashboard' ? (
                <motion.span
                  layoutId="public-nav-underline"
                  className="absolute inset-x-0 -bottom-0.5 h-[1.5px] bg-[var(--rc-accent)]"
                />
              ) : null}
            </Link>
          ) : (
            <Link
              to="/login"
              className={navLinkClass(location.pathname === '/login')}
            >
              <span>Login</span>
              {location.pathname === '/login' ? (
                <motion.span
                  layoutId="public-nav-underline"
                  className="absolute inset-x-0 -bottom-0.5 h-[1.5px] bg-[var(--rc-accent)]"
                />
              ) : null}
            </Link>
          )}
        </nav>

        <div className="flex items-center gap-2.5 sm:gap-3 shrink-0">
          <ThemeToggle />

          {isAuthenticated ? (
            <motion.button
              type="button"
              whileTap={{ scale: 0.985 }}
              onClick={handleLogout}
              className="hidden md:inline-flex items-center px-4 py-2 text-[13px] font-medium rounded-md border border-[var(--rc-border)] bg-[var(--rc-btn-sec-bg)] hover:bg-[var(--rc-btn-sec-hover)] hover:border-[var(--rc-border-strong)] text-[var(--rc-ink)] transition-colors whitespace-nowrap shrink-0 cursor-pointer"
            >
              Logout
            </motion.button>
          ) : (
            <motion.div whileTap={{ scale: 0.985 }} className="hidden md:block">
              <Link
                to="/register"
                className="inline-flex items-center px-4 py-2 text-[13px] font-semibold rounded-md bg-[var(--rc-cta-bg)] hover:bg-[var(--rc-cta-hover)] text-[var(--rc-cta-ink)] shadow-[var(--rc-shadow-cta)] transition-colors whitespace-nowrap shrink-0"
              >
                Get started
              </Link>
            </motion.div>
          )}

          <button
            type="button"
            onClick={() => setMobileMenuOpen((prev) => !prev)}
            aria-label={mobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
            aria-expanded={mobileMenuOpen}
            className="md:hidden p-2 rounded-md border border-[var(--rc-border)] bg-[var(--rc-btn-sec-bg)] hover:bg-[var(--rc-btn-sec-hover)] text-[var(--rc-ink)] transition-colors cursor-pointer"
          >
            {mobileMenuOpen ? <X className="w-4 h-4" /> : <Menu className="w-4 h-4" />}
          </button>
        </div>
      </div>

      <AnimatePresence>
        {mobileMenuOpen ? (
          <motion.div
            initial={{ opacity: 0, y: -6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -6 }}
            transition={{ duration: 0.16, ease: EDITORIAL_EASE }}
            className="md:hidden border-t border-[var(--rc-border)] bg-[var(--rc-surface)] shadow-[var(--rc-shadow-elevated)] px-5 py-4 space-y-3"
          >
            <nav aria-label="Mobile navigation" className="flex flex-col space-y-2.5 text-[14px] font-medium">
              {onLanding ? (
                <>
                  <a
                    href="#how-it-works"
                    onClick={() => setMobileMenuOpen(false)}
                    className="text-[var(--rc-ink)] py-1"
                  >
                    How it works
                  </a>
                  <a
                    href="#about"
                    onClick={() => setMobileMenuOpen(false)}
                    className="text-[var(--rc-ink)] py-1"
                  >
                    About
                  </a>
                </>
              ) : (
                <Link
                  to="/"
                  onClick={() => setMobileMenuOpen(false)}
                  className="text-[var(--rc-ink)] py-1"
                >
                  Home
                </Link>
              )}

              {isAuthenticated ? (
                <>
                  <Link
                    to="/dashboard"
                    onClick={() => setMobileMenuOpen(false)}
                    className="text-[var(--rc-ink)] py-1"
                  >
                    Dashboard
                  </Link>
                  <button
                    type="button"
                    onClick={handleLogout}
                    className="mt-1 w-full px-4 py-2.5 text-[13px] font-medium rounded-md border border-[var(--rc-border)] bg-[var(--rc-btn-soft-bg)] hover:bg-[var(--rc-btn-soft-hover)] text-[var(--rc-ink)] text-center cursor-pointer"
                  >
                    Logout
                  </button>
                </>
              ) : (
                <>
                  <Link
                    to="/login"
                    onClick={() => setMobileMenuOpen(false)}
                    className="text-[var(--rc-ink)] py-1"
                  >
                    Login
                  </Link>
                  <Link
                    to="/register"
                    onClick={() => setMobileMenuOpen(false)}
                    className="mt-1 w-full px-4 py-2.5 text-[13px] font-semibold rounded-md bg-[var(--rc-cta-bg)] hover:bg-[var(--rc-cta-hover)] text-[var(--rc-cta-ink)] text-center"
                  >
                    Get started
                  </Link>
                </>
              )}
            </nav>
          </motion.div>
        ) : null}
      </AnimatePresence>
    </header>
  );
}
