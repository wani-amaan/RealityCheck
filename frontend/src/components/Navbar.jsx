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
        ? 'text-[#202522] dark:text-[var(--rc-ink)]'
        : 'text-[#777970] hover:text-[#202522] dark:text-[var(--rc-ink-secondary)] dark:hover:text-[var(--rc-ink)]'
    }`;

  return (
    <header className="sticky top-0 z-30 border-b border-[#DEDCD3] dark:border-[var(--rc-border)] bg-[#F5F2EA]/95 dark:bg-[var(--rc-header-glass)] backdrop-blur-md">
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
                  className="absolute inset-x-0 -bottom-0.5 h-[1.5px] bg-[#245B49] dark:bg-[var(--rc-accent)]"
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
                  className="absolute inset-x-0 -bottom-0.5 h-[1.5px] bg-[#245B49] dark:bg-[var(--rc-accent)]"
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
              className="hidden md:inline-flex items-center px-4 py-2 text-[13px] font-medium rounded-md border border-[#DEDCD3] bg-[#FFFEFA] hover:bg-[#EFECE3] text-[#202522] dark:border-[var(--rc-border)] dark:bg-[var(--rc-elevated)] dark:hover:bg-[var(--rc-elevated-hover)] dark:hover:border-[var(--rc-border-strong)] dark:text-[var(--rc-ink)] transition-colors whitespace-nowrap shrink-0 cursor-pointer"
            >
              Logout
            </motion.button>
          ) : (
            <motion.div whileTap={{ scale: 0.985 }} className="hidden md:block">
              <Link
                to="/register"
                className="inline-flex items-center px-4 py-2 text-[13px] font-semibold rounded-md bg-[#245B49] hover:bg-[#1B4739] text-[#FFFEFA] dark:bg-[var(--rc-cta-bg)] dark:hover:bg-[var(--rc-cta-hover)] dark:text-[var(--rc-cta-ink)] dark:shadow-[var(--rc-shadow-cta)] transition-colors whitespace-nowrap shrink-0"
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
            className="md:hidden p-2 rounded-md border border-[#DEDCD3] bg-[#FFFEFA] text-[#202522] hover:bg-[#EFECE3] dark:border-[var(--rc-border)] dark:bg-[var(--rc-elevated)] dark:text-[var(--rc-ink)] dark:hover:bg-[var(--rc-elevated-hover)] transition-colors cursor-pointer"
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
            className="md:hidden border-t border-[#DEDCD3] bg-[#FFFEFA] dark:border-[var(--rc-border)] dark:bg-[var(--rc-surface)] dark:shadow-[var(--rc-shadow-elevated)] px-5 py-4 space-y-3"
          >
            <nav aria-label="Mobile navigation" className="flex flex-col space-y-2.5 text-[14px] font-medium">
              {onLanding ? (
                <>
                  <a
                    href="#how-it-works"
                    onClick={() => setMobileMenuOpen(false)}
                    className="text-[#202522] dark:text-[var(--rc-ink)] py-1"
                  >
                    How it works
                  </a>
                  <a
                    href="#about"
                    onClick={() => setMobileMenuOpen(false)}
                    className="text-[#202522] dark:text-[var(--rc-ink)] py-1"
                  >
                    About
                  </a>
                </>
              ) : (
                <Link
                  to="/"
                  onClick={() => setMobileMenuOpen(false)}
                  className="text-[#202522] dark:text-[var(--rc-ink)] py-1"
                >
                  Home
                </Link>
              )}

              {isAuthenticated ? (
                <>
                  <Link
                    to="/dashboard"
                    onClick={() => setMobileMenuOpen(false)}
                    className="text-[#202522] dark:text-[var(--rc-ink)] py-1"
                  >
                    Dashboard
                  </Link>
                  <button
                    type="button"
                    onClick={handleLogout}
                    className="mt-1 w-full px-4 py-2.5 text-[13px] font-medium rounded-md border border-[#DEDCD3] bg-[#F5F2EA] text-[#202522] dark:border-[var(--rc-border)] dark:bg-[var(--rc-elevated)] dark:hover:bg-[var(--rc-elevated-hover)] dark:text-[var(--rc-ink)] text-center cursor-pointer"
                  >
                    Logout
                  </button>
                </>
              ) : (
                <>
                  <Link
                    to="/login"
                    onClick={() => setMobileMenuOpen(false)}
                    className="text-[#202522] dark:text-[var(--rc-ink)] py-1"
                  >
                    Login
                  </Link>
                  <Link
                    to="/register"
                    onClick={() => setMobileMenuOpen(false)}
                    className="mt-1 w-full px-4 py-2.5 text-[13px] font-semibold rounded-md bg-[#245B49] text-[#FFFEFA] dark:bg-[var(--rc-cta-bg)] dark:hover:bg-[var(--rc-cta-hover)] dark:text-[var(--rc-cta-ink)] text-center"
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
