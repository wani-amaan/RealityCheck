import { useState } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'motion/react';
import { FilePlus2, Menu } from 'lucide-react';
import Sidebar from './Sidebar.jsx';
import ThemeToggle from './ThemeToggle.jsx';

export default function AppShell({
  title,
  breadcrumb = 'RealityCheck',
  showNewAction = true,
  children,
}) {
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="min-h-screen bg-[var(--rc-bg)] text-[var(--rc-ink)] flex">
      <Sidebar mobileOpen={mobileOpen} onClose={() => setMobileOpen(false)} />

      <div className="flex-1 min-w-0 flex flex-col">
        <header className="h-14 border-b border-[var(--rc-border)] bg-[var(--rc-header-glass)] backdrop-blur-md px-4 sm:px-8 flex items-center justify-between gap-4 sticky top-0 z-20">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation menu"
              className="lg:hidden p-2 rounded-md border border-[var(--rc-border)] bg-[var(--rc-btn-sec-bg)] hover:bg-[var(--rc-btn-sec-hover)] text-[var(--rc-ink)] cursor-pointer shrink-0"
            >
              <Menu className="w-4 h-4" />
            </button>
            <nav aria-label="Breadcrumb" className="min-w-0">
              <p className="text-[12px] font-mono text-[var(--rc-ink-secondary)] truncate flex items-center gap-2">
                <span>{breadcrumb}</span>
                <span aria-hidden="true" className="text-[var(--rc-ink-muted)]">/</span>
                <span className="text-[var(--rc-ink)] font-medium truncate">{title}</span>
              </p>
            </nav>
          </div>

          <div className="flex items-center gap-2.5 shrink-0">
            <ThemeToggle />

            {showNewAction ? (
              <motion.div whileTap={{ scale: 0.985 }} className="shrink-0">
                <Link
                  to="/investigate"
                  className="inline-flex items-center gap-1.5 px-3.5 py-2 text-[12px] font-semibold rounded-md bg-[var(--rc-cta-bg)] hover:bg-[var(--rc-cta-hover)] text-[var(--rc-cta-ink)] shadow-[var(--rc-shadow-cta)] transition-colors whitespace-nowrap shrink-0"
                >
                  <FilePlus2 className="w-3.5 h-3.5" aria-hidden="true" />
                  <span className="hidden sm:inline">New investigation</span>
                  <span className="sm:hidden">Investigate</span>
                </Link>
              </motion.div>
            ) : null}
          </div>
        </header>

        <main className="flex-1 max-w-5xl w-full mx-auto px-4 sm:px-8 py-8 sm:py-10">
          {children}
        </main>
      </div>
    </div>
  );
}
