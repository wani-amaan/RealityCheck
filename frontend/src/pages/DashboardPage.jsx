import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'motion/react';
import { FilePlus2, SearchCheck } from 'lucide-react';
import AppShell from '../components/AppShell.jsx';
import AssessmentBadge from '../components/AssessmentBadge.jsx';
import ErrorMessage from '../components/ErrorMessage.jsx';
import InvestigationCard from '../components/InvestigationCard.jsx';
import LoadingSpinner from '../components/LoadingSpinner.jsx';
import { PageTransition } from '../components/MotionPrimitives.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import {
  deleteInvestigation,
  extractApiError,
  fetchDashboard,
} from '../services/api.js';
import { formatDate } from '../utils/formatters.js';

export default function DashboardPage() {
  const { user } = useAuth();
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [deletingId, setDeletingId] = useState(null);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await fetchDashboard();
      setDashboard(data);
    } catch (err) {
      setError(extractApiError(err, 'Failed to load dashboard data.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const handleDelete = async (id) => {
    setDeletingId(id);
    setError('');
    try {
      await deleteInvestigation(id);
      await loadDashboard();
    } catch (err) {
      setError(extractApiError(err, 'Unable to delete investigation.'));
    } finally {
      setDeletingId(null);
    }
  };

  const recentItems = dashboard?.recent_investigations || [];
  const totalCount = dashboard?.total_investigations ?? 0;
  const completedCount =
    dashboard?.completed_investigations ??
    recentItems.filter((item) => item.status === 'completed').length;
  const latestItem = recentItems[0] || null;

  return (
    <AppShell title="Overview" breadcrumb="RealityCheck">
      <PageTransition className="space-y-8">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 pb-6 border-b border-[#DEDCD3] dark:border-[var(--rc-border)]">
          <div className="space-y-1.5">
            <p className="font-mono text-[11px] text-[#777970] dark:text-[var(--rc-ink-secondary)]">
              Signed in as {dashboard?.user_name || user?.name}
            </p>
            <h1 className="font-serif text-[36px] sm:text-[42px] font-normal tracking-[-0.02em] text-[#202522] dark:text-[var(--rc-ink)] leading-[1.1]">
              Your investigation desk
            </h1>
            <p className="text-[15px] text-[#777970] dark:text-[var(--rc-ink-secondary)]">
              Review your recent investigations and continue where you left off.
            </p>
          </div>

          <motion.div whileTap={{ scale: 0.985 }} className="self-start sm:self-auto shrink-0">
            <Link
              to="/investigate"
              className="inline-flex items-center gap-2 px-5 py-2.5 text-[13px] font-semibold rounded-md bg-[#245B49] hover:bg-[#1B4739] text-[#FFFEFA] dark:bg-[var(--rc-cta-bg)] dark:hover:bg-[var(--rc-cta-hover)] dark:text-[var(--rc-cta-ink)] dark:shadow-[var(--rc-shadow-cta)] transition-colors whitespace-nowrap"
            >
              <FilePlus2 className="w-4 h-4" aria-hidden="true" />
              <span>New investigation</span>
            </Link>
          </motion.div>
        </div>

        {error ? (
          <ErrorMessage
            title="Could not load dashboard"
            message={error}
            onDismiss={() => setError('')}
          />
        ) : null}

        {loading ? (
          <div className="rounded-lg bg-[#FFFEFA] border border-[#DEDCD3] dark:bg-[var(--rc-surface)] dark:border-[var(--rc-border)] dark:shadow-[var(--rc-shadow-card)] p-12 flex justify-center">
            <LoadingSpinner label="Loading your investigation desk..." />
          </div>
        ) : (
          <>
            <div className="rounded-lg bg-[#FFFEFA] border border-[#DEDCD3] grid grid-cols-1 md:grid-cols-3 divide-y md:divide-y-0 md:divide-x divide-[#DEDCD3] dark:bg-[var(--rc-surface)] dark:border-[var(--rc-border)] dark:divide-[var(--rc-border)] dark:shadow-[var(--rc-shadow-card)]">
              <section className="p-5 sm:p-6">
                <p className="font-mono text-[11px] text-[#777970] dark:text-[var(--rc-ink-secondary)]">
                  Total investigations
                </p>
                <p className="mt-2 font-serif text-4xl font-normal tabular-nums text-[#202522] dark:text-[var(--rc-ink)]">
                  {totalCount}
                </p>
                <p className="mt-1.5 text-[12px] text-[#777970] dark:text-[var(--rc-ink-secondary)]">
                  Stored privately in your archive
                </p>
              </section>

              <section className="p-5 sm:p-6">
                <p className="font-mono text-[11px] text-[#777970] dark:text-[var(--rc-ink-secondary)]">
                  Completed investigations
                </p>
                <p className="mt-2 font-serif text-4xl font-normal tabular-nums text-[#202522] dark:text-[var(--rc-ink)]">
                  {completedCount}
                </p>
                <p className="mt-1.5 text-[12px] text-[#777970] dark:text-[var(--rc-ink-secondary)]">
                  With verified source citations
                </p>
              </section>

              <section className="p-5 sm:p-6 flex flex-col justify-between gap-2">
                <p className="font-mono text-[11px] text-[#777970] dark:text-[var(--rc-ink-secondary)]">
                  Recent activity
                </p>
                {latestItem ? (
                  <div className="space-y-2">
                    <p className="font-mono text-[13px] tabular-nums text-[#202522] dark:text-[var(--rc-ink)]">
                      {formatDate(latestItem.created_at, 'None yet')}
                    </p>
                    <AssessmentBadge assessment={latestItem.assessment} />
                  </div>
                ) : (
                  <p className="text-[13px] text-[#777970] dark:text-[var(--rc-ink-secondary)]">
                    No completed investigations recorded yet.
                  </p>
                )}
              </section>
            </div>

            <section className="space-y-3">
              <div className="flex items-center justify-between gap-4 pb-2 border-b border-[#DEDCD3] dark:border-[var(--rc-border)]">
                <h2 className="font-serif text-2xl font-normal text-[#202522] dark:text-[var(--rc-ink)]">
                  Recent investigations
                </h2>
                <Link
                  to="/history"
                  className="text-[13px] font-medium text-[#245B49] hover:text-[#1B4739] dark:text-[var(--rc-accent)] dark:hover:text-[var(--rc-accent-hover)] transition-colors whitespace-nowrap"
                >
                  View all history →
                </Link>
              </div>

              {recentItems.length ? (
                <div className="rounded-lg bg-[#FFFEFA] border border-[#DEDCD3] dark:bg-[var(--rc-surface)] dark:border-[var(--rc-border)] dark:shadow-[var(--rc-shadow-card)] px-5 sm:px-6 divide-y divide-[#DEDCD3] dark:divide-[var(--rc-border)]">
                  {recentItems.map((item) => (
                    <InvestigationCard
                      key={item.id}
                      investigation={item}
                      onDelete={handleDelete}
                      deleting={deletingId === item.id}
                    />
                  ))}
                </div>
              ) : (
                <div className="rounded-lg bg-[#FFFEFA] border border-dashed border-[#C9C5B9] dark:bg-[var(--rc-surface)] dark:border-[var(--rc-border-strong)] p-10 sm:p-12 text-center">
                  <SearchCheck
                    className="w-7 h-7 text-[#245B49] dark:text-[var(--rc-accent)] mx-auto mb-3"
                    aria-hidden="true"
                  />
                  <h3 className="font-serif text-2xl font-normal text-[#202522] dark:text-[var(--rc-ink)] mb-1.5">
                    Your desk is ready for its first claim
                  </h3>
                  <p className="text-[14px] text-[#777970] dark:text-[var(--rc-ink-secondary)] max-w-md mx-auto mb-6 leading-relaxed">
                    Submit a factual claim to retrieve external reporting, compare
                    evidence perspectives, and save a structured report here.
                  </p>
                  <Link
                    to="/investigate"
                    className="inline-flex items-center gap-2 px-5 py-2.5 text-[13px] font-semibold rounded-md bg-[#245B49] hover:bg-[#1B4739] text-[#FFFEFA] dark:bg-[var(--rc-cta-bg)] dark:hover:bg-[var(--rc-cta-hover)] dark:text-[var(--rc-cta-ink)] dark:shadow-[var(--rc-shadow-cta)] transition-colors"
                  >
                    <FilePlus2 className="w-4 h-4" aria-hidden="true" />
                    <span>Start an investigation</span>
                  </Link>
                </div>
              )}
            </section>
          </>
        )}
      </PageTransition>
    </AppShell>
  );
}
