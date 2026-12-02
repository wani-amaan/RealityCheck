import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  ChevronLeft,
  ChevronRight,
  FilePlus2,
  Search,
  Trash2,
} from 'lucide-react';
import AppShell from '../components/AppShell.jsx';
import AssessmentBadge from '../components/AssessmentBadge.jsx';
import ConfirmDialog from '../components/ConfirmDialog.jsx';
import ErrorMessage from '../components/ErrorMessage.jsx';
import LoadingSpinner from '../components/LoadingSpinner.jsx';
import { PageTransition } from '../components/MotionPrimitives.jsx';
import {
  deleteInvestigation,
  extractApiError,
  listInvestigations,
} from '../services/api.js';
import { formatDate } from '../utils/formatters.js';

const ASSESSMENT_FILTERS = [
  'all',
  'Strongly supported by retrieved evidence',
  'Partially supported',
  'Mixed evidence',
  'Not supported by retrieved evidence',
  'Insufficient evidence',
  'Pending analysis',
];

export default function HistoryPage() {
  const [searchInput, setSearchInput] = useState('');
  const [appliedQuery, setAppliedQuery] = useState('');
  const [assessment, setAssessment] = useState('all');
  const [page, setPage] = useState(1);

  const [data, setData] = useState({
    items: [],
    total: 0,
    page: 1,
    page_size: 10,
    total_pages: 1,
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [pendingDelete, setPendingDelete] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const loadHistory = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const response = await listInvestigations({
        q: appliedQuery,
        assessment,
        page,
        pageSize: 8,
      });
      setData(response);
    } catch (err) {
      setError(extractApiError(err, 'Unable to load investigation history.'));
    } finally {
      setLoading(false);
    }
  }, [appliedQuery, assessment, page]);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  const handleSearchSubmit = (event) => {
    event.preventDefault();
    setPage(1);
    setAppliedQuery(searchInput);
  };

  const handleAssessmentChange = (value) => {
    setPage(1);
    setAssessment(value);
  };

  const handleConfirmDelete = async () => {
    if (!pendingDelete || deleting) return;
    setDeleting(true);
    setError('');
    try {
      await deleteInvestigation(pendingDelete.id);
      setPendingDelete(null);
      if (data.items.length === 1 && page > 1) {
        setPage((prev) => prev - 1);
      } else {
        await loadHistory();
      }
    } catch (err) {
      setError(extractApiError(err, 'Unable to delete investigation.'));
      setPendingDelete(null);
    } finally {
      setDeleting(false);
    }
  };

  return (
    <AppShell title="Investigation history" breadcrumb="RealityCheck">
      <PageTransition className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 pb-6 border-b border-[#DEDCD3] dark:border-[var(--rc-border)]">
          <div className="space-y-1.5">
            <p className="font-mono text-[11px] text-[#245B49] dark:text-[var(--rc-accent)]">
              Archive ledger
            </p>
            <h1 className="font-serif text-[36px] sm:text-[42px] font-normal tracking-[-0.02em] text-[#202522] dark:text-[var(--rc-ink)] leading-[1.1]">
              Investigation history
            </h1>
            <p className="text-[15px] text-[#777970] dark:text-[var(--rc-ink-secondary)]">
              Search previous claims, filter by evidence assessment, or inspect saved reports.
            </p>
          </div>
          <span className="text-[12px] font-mono tabular-nums text-[#777970] dark:text-[var(--rc-ink-secondary)]">
            {data.total} {data.total === 1 ? 'record' : 'records'}
          </span>
        </div>

        <div className="rounded-lg bg-[#FFFEFA] border border-[#DEDCD3] dark:bg-[var(--rc-surface)] dark:border-[var(--rc-border)] dark:shadow-[var(--rc-shadow-card)] p-3.5 flex flex-col md:flex-row items-stretch md:items-center gap-3">
          <form onSubmit={handleSearchSubmit} className="flex-1 flex gap-2">
            <div className="relative flex-1">
              <Search
                className="w-4 h-4 text-[#777970] dark:text-[var(--rc-ink-secondary)] absolute left-3 top-1/2 -translate-y-1/2"
                aria-hidden="true"
              />
              <input
                type="search"
                value={searchInput}
                onChange={(e) => {
                  const nextValue = e.target.value;
                  setSearchInput(nextValue);
                  if (!nextValue && appliedQuery) {
                    setAppliedQuery('');
                    setPage(1);
                  }
                }}
                placeholder="Search by claim text..."
                aria-label="Search investigations by claim"
                className="w-full rounded-md bg-[#F5F2EA]/50 border border-[#DEDCD3] focus:border-[#245B49] pl-9 pr-3.5 py-2 text-[13.5px] text-[#202522] placeholder:text-[#777970]/65 dark:bg-[var(--rc-recessed)] dark:border-[var(--rc-border)] dark:focus:border-[var(--rc-accent)] dark:text-[var(--rc-ink)] dark:placeholder:text-[var(--rc-ink-muted)] focus:outline-none transition-colors"
              />
            </div>
            <button
              type="submit"
              className="px-4 py-2 text-[13px] font-medium rounded-md border border-[#DEDCD3] bg-[#F5F2EA] hover:bg-[#EFECE3] text-[#202522] dark:border-[var(--rc-border)] dark:bg-[var(--rc-elevated)] dark:hover:bg-[var(--rc-elevated-hover)] dark:hover:border-[var(--rc-border-strong)] dark:text-[var(--rc-ink)] transition-colors whitespace-nowrap shrink-0 cursor-pointer"
            >
              Search
            </button>
          </form>

          <div className="flex items-center gap-2">
            <label htmlFor="assessment-filter" className="text-[12px] font-mono text-[#777970] dark:text-[var(--rc-ink-secondary)] shrink-0">
              Filter:
            </label>
            <select
              id="assessment-filter"
              value={assessment}
              onChange={(e) => handleAssessmentChange(e.target.value)}
              className="w-full md:w-auto rounded-md bg-[#F5F2EA]/50 border border-[#DEDCD3] focus:border-[#245B49] px-3 py-2 text-[13px] text-[#202522] dark:bg-[var(--rc-recessed)] dark:border-[var(--rc-border)] dark:focus:border-[var(--rc-accent)] dark:text-[var(--rc-ink)] focus:outline-none transition-colors"
            >
              {ASSESSMENT_FILTERS.map((opt) => (
                <option key={opt} value={opt}>
                  {opt === 'all' ? 'All assessments' : opt}
                </option>
              ))}
            </select>
          </div>
        </div>

        {error ? (
          <ErrorMessage
            title="Could not load history"
            message={error}
            onDismiss={() => setError('')}
          />
        ) : null}

        {loading ? (
          <div className="rounded-lg bg-[#FFFEFA] border border-[#DEDCD3] dark:bg-[var(--rc-surface)] dark:border-[var(--rc-border)] dark:shadow-[var(--rc-shadow-card)] p-12 flex justify-center">
            <LoadingSpinner label="Loading investigation archive..." />
          </div>
        ) : data.items.length === 0 ? (
          <div className="rounded-lg bg-[#FFFEFA] border border-dashed border-[#C9C5B9] dark:bg-[var(--rc-surface)] dark:border-[var(--rc-border-strong)] p-10 text-center">
            <h2 className="font-serif text-2xl font-normal text-[#202522] dark:text-[var(--rc-ink)] mb-1.5">
              No matching investigations found
            </h2>
            <p className="text-[14px] text-[#777970] dark:text-[var(--rc-ink-secondary)] max-w-md mx-auto mb-6">
              {appliedQuery || assessment !== 'all'
                ? 'Try clearing your search term or selecting a different assessment filter.'
                : 'Submit your first factual claim to begin building your investigation archive.'}
            </p>
            {appliedQuery || assessment !== 'all' ? (
              <button
                type="button"
                onClick={() => {
                  setSearchInput('');
                  setAppliedQuery('');
                  setAssessment('all');
                  setPage(1);
                }}
                className="px-4 py-2 text-[13px] font-medium rounded-md border border-[#DEDCD3] bg-[#F5F2EA] hover:bg-[#EFECE3] text-[#202522] dark:border-[var(--rc-border)] dark:bg-[var(--rc-elevated)] dark:hover:bg-[var(--rc-elevated-hover)] dark:text-[var(--rc-ink)] transition-colors cursor-pointer"
              >
                Reset filters
              </button>
            ) : (
              <Link
                to="/investigate"
                className="inline-flex items-center gap-2 px-5 py-2.5 text-[13px] font-semibold rounded-md bg-[#245B49] hover:bg-[#1B4739] text-[#FFFEFA] dark:bg-[var(--rc-cta-bg)] dark:hover:bg-[var(--rc-cta-hover)] dark:text-[var(--rc-cta-ink)] dark:shadow-[var(--rc-shadow-cta)] transition-colors"
              >
                <FilePlus2 className="w-4 h-4" aria-hidden="true" />
                <span>New investigation</span>
              </Link>
            )}
          </div>
        ) : (
          <div className="space-y-4">
            <div className="rounded-lg bg-[#FFFEFA] border border-[#DEDCD3] dark:bg-[var(--rc-surface)] dark:border-[var(--rc-border)] dark:shadow-[var(--rc-shadow-card)] overflow-hidden">
              <div className="hidden md:grid md:grid-cols-12 gap-4 px-5 py-3 border-b border-[#DEDCD3] bg-[#F5F2EA]/70 dark:border-[var(--rc-border)] dark:bg-[var(--rc-surface-band)] text-[11px] font-mono text-[#777970] dark:text-[var(--rc-ink-secondary)]">
                <div className="col-span-5">Claim</div>
                <div className="col-span-3">Assessment</div>
                <div className="col-span-2">Date</div>
                <div className="col-span-1 text-right">Evidence</div>
                <div className="col-span-1 text-right">Action</div>
              </div>

              <div className="divide-y divide-[#DEDCD3] dark:divide-[var(--rc-border)]">
                {data.items.map((item) => (
                  <div
                    key={item.id}
                    className="px-5 py-4 hover:bg-[#F5F2EA]/55 dark:hover:bg-[var(--rc-elevated)] transition-colors grid grid-cols-1 md:grid-cols-12 gap-3 md:gap-4 items-start md:items-center"
                  >
                    <div className="md:col-span-5 min-w-0 space-y-1">
                      <Link
                        to={`/investigations/${item.id}`}
                        className="font-serif text-[17px] font-medium text-[#202522] hover:text-[#245B49] dark:text-[var(--rc-ink)] dark:hover:text-[var(--rc-accent)] transition-colors leading-snug line-clamp-2 block"
                      >
                        {item.original_claim}
                      </Link>
                      <p className="text-[11px] font-mono text-[#777970] dark:text-[var(--rc-ink-secondary)]">
                        {item.category || 'General'} · #{item.id}
                      </p>
                    </div>

                    <div className="md:col-span-3">
                      <AssessmentBadge assessment={item.assessment} />
                    </div>

                    <div className="md:col-span-2 text-[12px] font-mono tabular-nums text-[#777970] dark:text-[var(--rc-ink-secondary)]">
                      {formatDate(item.created_at, 'Unknown')}
                    </div>

                    <div className="md:col-span-1 md:text-right text-[12px] font-mono tabular-nums text-[#202522] dark:text-[var(--rc-ink)]">
                      {item.evidence_count ?? 0}
                      <span className="md:hidden text-[#777970] dark:text-[var(--rc-ink-secondary)] ml-1">
                        {(item.evidence_count ?? 0) === 1 ? 'source' : 'sources'}
                      </span>
                    </div>

                    <div className="md:col-span-1 flex items-center md:justify-end gap-3 pt-1 md:pt-0">
                      <Link
                        to={`/investigations/${item.id}`}
                        aria-label={`View report ${item.id}`}
                        className="inline-flex items-center gap-1 text-[12px] font-medium text-[#245B49] hover:text-[#1B4739] dark:text-[var(--rc-accent)] dark:hover:text-[var(--rc-accent-hover)] transition-colors whitespace-nowrap"
                      >
                        <span className="md:hidden">View</span>
                        <ArrowRight className="w-4 h-4" aria-hidden="true" />
                      </Link>

                      <button
                        type="button"
                        onClick={() => setPendingDelete(item)}
                        aria-label={`Delete report ${item.id}`}
                        className="p-1 rounded text-[#777970] hover:text-[#8F352E] dark:text-[var(--rc-ink-secondary)] dark:hover:text-[var(--rc-contradict-ink)] transition-colors cursor-pointer"
                      >
                        <Trash2 className="w-3.5 h-3.5" aria-hidden="true" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {data.total_pages > 1 ? (
              <div className="pt-2 flex items-center justify-between gap-4">
                <p className="text-[12px] font-mono tabular-nums text-[#777970] dark:text-[var(--rc-ink-secondary)]">
                  Page {data.page} of {data.total_pages}
                </p>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    disabled={page <= 1}
                    onClick={() => setPage((p) => Math.max(1, p - 1))}
                    className="inline-flex items-center gap-1 px-3.5 py-2 text-[12px] font-medium rounded-md border border-[#DEDCD3] bg-[#FFFEFA] text-[#202522] hover:bg-[#EFECE3] dark:border-[var(--rc-border)] dark:bg-[var(--rc-elevated)] dark:text-[var(--rc-ink)] dark:hover:bg-[var(--rc-elevated-hover)] disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer"
                  >
                    <ChevronLeft className="w-3.5 h-3.5" aria-hidden="true" />
                    <span>Previous</span>
                  </button>
                  <button
                    type="button"
                    disabled={page >= data.total_pages}
                    onClick={() => setPage((p) => Math.min(data.total_pages, p + 1))}
                    className="inline-flex items-center gap-1 px-3.5 py-2 text-[12px] font-medium rounded-md border border-[#DEDCD3] bg-[#FFFEFA] text-[#202522] hover:bg-[#EFECE3] dark:border-[var(--rc-border)] dark:bg-[var(--rc-elevated)] dark:text-[var(--rc-ink)] dark:hover:bg-[var(--rc-elevated-hover)] disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer"
                  >
                    <span>Next</span>
                    <ChevronRight className="w-3.5 h-3.5" aria-hidden="true" />
                  </button>
                </div>
              </div>
            ) : null}
          </div>
        )}

        <ConfirmDialog
          open={Boolean(pendingDelete)}
          title="Delete investigation report"
          description={
            pendingDelete
              ? `Permanently delete report #${pendingDelete.id} ("${pendingDelete.original_claim.slice(
                  0,
                  90
                )}${pendingDelete.original_claim.length > 90 ? '...' : ''}")?`
              : ''
          }
          confirmLabel="Delete report"
          loading={deleting}
          onConfirm={handleConfirmDelete}
          onCancel={() => setPendingDelete(null)}
        />
      </PageTransition>
    </AppShell>
  );
}
