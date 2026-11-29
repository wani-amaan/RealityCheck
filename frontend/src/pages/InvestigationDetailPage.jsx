import { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  CheckCircle2,
  Clock,
  HelpCircle,
  Info,
  PlusCircle,
  Scale,
  Trash2,
  XCircle,
} from 'lucide-react';
import AppShell from '../components/AppShell.jsx';
import AssessmentBadge from '../components/AssessmentBadge.jsx';
import ConfirmDialog from '../components/ConfirmDialog.jsx';
import ErrorMessage from '../components/ErrorMessage.jsx';
import EvidenceCard from '../components/EvidenceCard.jsx';
import LoadingSpinner from '../components/LoadingSpinner.jsx';
import { PageTransition } from '../components/MotionPrimitives.jsx';
import {
  deleteInvestigation,
  extractApiError,
  getInvestigation,
} from '../services/api.js';
import { formatDateTime } from '../utils/formatters.js';

const EVIDENCE_SECTIONS = [
  {
    key: 'supports',
    letter: 'A',
    title: 'Supporting evidence',
    emptyText: 'No retrieved sources directly supported this claim.',
    icon: CheckCircle2,
    headerClasses: 'bg-[#DCE9DF]/65 border-[#C2D7C7] text-[#1D4A3B]',
  },
  {
    key: 'contradicts',
    letter: 'B',
    title: 'Contradicting evidence',
    emptyText: 'No retrieved sources directly contradicted this claim.',
    icon: XCircle,
    headerClasses: 'bg-[#F1DEDA]/75 border-[#DFC0B9] text-[#6E2924]',
  },
  {
    key: 'contextual',
    letter: 'C',
    title: 'Contextual evidence',
    emptyText: 'No retrieved sources were categorized solely as background context.',
    icon: Info,
    headerClasses: 'bg-[#F2E8CE]/75 border-[#E2D3AA] text-[#5C491F]',
  },
  {
    key: 'insufficient',
    letter: 'D',
    title: 'Insufficient evidence',
    emptyText: 'No retrieved sources were marked as insufficient or inconclusive.',
    icon: HelpCircle,
    headerClasses: 'bg-[#EFECE3] border-[#DEDCD3] text-[#4D504A]',
  },
];

export default function InvestigationDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [investigation, setInvestigation] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [activeFilter, setActiveFilter] = useState('all');
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState('');

  useEffect(() => {
    let active = true;
    const isValidId = /^\d+$/.test(String(id || ''));
    if (!isValidId) {
      setLoading(false);
      setError(
        'Invalid investigation ID in the URL. Open a saved report from History or run a new investigation.'
      );
      return () => {
        active = false;
      };
    }

    const load = async () => {
      setLoading(true);
      setError('');
      setDeleteError('');
      setConfirmOpen(false);
      setActiveFilter('all');
      try {
        const data = await getInvestigation(id);
        if (active) {
          setInvestigation(data);
        }
      } catch (err) {
        if (active) {
          setError(extractApiError(err, 'Unable to load investigation report.'));
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    };
    load();
    return () => {
      active = false;
    };
  }, [id]);

  const groupedEvidence = useMemo(() => {
    const groups = {
      supports: [],
      contradicts: [],
      contextual: [],
      insufficient: [],
    };
    const items = investigation?.evidence_items || [];
    for (const item of items) {
      if (groups[item.classification]) {
        groups[item.classification].push(item);
      } else {
        groups.insufficient.push(item);
      }
    }
    return groups;
  }, [investigation]);

  const totalSources = investigation?.evidence_items?.length ?? 0;

  const visibleSections = useMemo(() => {
    if (activeFilter !== 'all') {
      return EVIDENCE_SECTIONS.filter((section) => section.key === activeFilter);
    }
    // Always show A, B, C; show D when insufficient sources exist
    return EVIDENCE_SECTIONS.filter(
      (section) =>
        section.key !== 'insufficient' || groupedEvidence.insufficient.length > 0
    );
  }, [activeFilter, groupedEvidence.insufficient.length]);

  const handleDeleteReport = async () => {
    if (!investigation?.id || deleting) return;
    setDeleting(true);
    setDeleteError('');
    try {
      await deleteInvestigation(investigation.id);
      navigate('/history', { replace: true });
    } catch (err) {
      setDeleteError(extractApiError(err, 'Could not delete this report.'));
      setDeleting(false);
      setConfirmOpen(false);
    }
  };

  return (
    <AppShell title={`Report #${id}`} breadcrumb="Investigations">
      <PageTransition className="space-y-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Link
            to="/history"
            className="inline-flex items-center gap-1.5 text-[13px] font-medium text-[#777970] hover:text-[#202522] transition-colors whitespace-nowrap"
          >
            <ArrowLeft className="w-4 h-4" aria-hidden="true" />
            <span>Back to history</span>
          </Link>

          {investigation ? (
            <div className="flex flex-wrap items-center gap-2.5">
              <Link
                to="/investigate"
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-md border border-[#DEDCD3] bg-[#FFFEFA] hover:bg-[#EFECE3] text-[12px] font-medium text-[#202522] transition-colors whitespace-nowrap"
              >
                <PlusCircle className="w-3.5 h-3.5 text-[#245B49]" aria-hidden="true" />
                <span>Start another investigation</span>
              </Link>

              <button
                type="button"
                onClick={() => setConfirmOpen(true)}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-md border border-[#DEDCD3] bg-[#FFFEFA] hover:border-[#D8B4AD] hover:text-[#8F352E] text-[12px] font-medium text-[#777970] transition-colors cursor-pointer whitespace-nowrap"
              >
                <Trash2 className="w-3.5 h-3.5" aria-hidden="true" />
                <span>Delete investigation</span>
              </button>
            </div>
          ) : null}
        </div>

        {deleteError ? (
          <ErrorMessage title="Delete failed" message={deleteError} />
        ) : null}

        {loading ? (
          <div className="rounded-lg bg-[#FFFEFA] border border-[#DEDCD3] p-12 flex justify-center">
            <LoadingSpinner label="Loading investigation report..." />
          </div>
        ) : error ? (
          <ErrorMessage title="Report unavailable" message={error} />
        ) : investigation ? (
          <article className="space-y-10">
            <header className="rounded-lg bg-[#FFFEFA] border border-[#DEDCD3] p-6 sm:p-8 space-y-6">
              <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-[#DEDCD3]">
                <div className="flex flex-wrap items-center gap-2 text-[11px] font-mono text-[#777970] tabular-nums">
                  <span className="text-[#245B49] font-medium">
                    INVESTIGATION #{investigation.id}
                  </span>
                  <span aria-hidden="true">·</span>
                  <span>{formatDateTime(investigation.created_at)}</span>
                  <span aria-hidden="true">·</span>
                  <span>{investigation.category || 'General'}</span>
                  <span aria-hidden="true">·</span>
                  <span>
                    {totalSources} {totalSources === 1 ? 'source' : 'sources'}
                  </span>
                </div>
                <AssessmentBadge assessment={investigation.assessment} />
              </div>

              <div className="space-y-2">
                <p className="font-mono text-[11px] text-[#777970]">
                  Claim examined
                </p>
                <h1 className="font-serif text-[28px] sm:text-[38px] font-normal tracking-[-0.02em] text-[#202522] leading-[1.15] text-balance">
                  &ldquo;{investigation.original_claim}&rdquo;
                </h1>
              </div>

              <div className="rounded-md border border-[#DEDCD3] bg-[#F5F2EA]/75 p-5 flex flex-col sm:flex-row sm:items-start justify-between gap-4">
                <div className="space-y-1.5">
                  <div className="flex items-center gap-2 text-[11px] font-mono text-[#777970]">
                    <Scale className="w-3.5 h-3.5 text-[#245B49]" aria-hidden="true" />
                    <span>Overall assessment of retrieved evidence</span>
                  </div>
                  <p className="font-serif text-xl font-medium text-[#202522]">
                    {investigation.assessment}
                  </p>
                  <p className="text-[13px] text-[#777970] leading-relaxed max-w-2xl">
                    This classification reflects only the web snippets retrieved for this
                    investigation—not absolute truth or unretrieved primary studies.
                  </p>
                </div>
              </div>

              <div className="pt-2 space-y-2">
                <h2 className="font-mono text-[11px] text-[#777970]">
                  Investigation summary
                </h2>
                <p className="text-[16px] text-[#202522] leading-[1.75] max-w-prose">
                  {investigation.summary}
                </p>
              </div>
            </header>

            {investigation.status === 'pending' ? (
              <section className="rounded-lg bg-[#FFFEFA] border border-[#DEDCD3] p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div className="flex items-start gap-3">
                  <Clock
                    className="w-5 h-5 text-[#245B49] shrink-0 mt-0.5"
                    aria-hidden="true"
                  />
                  <div className="text-[14px] text-[#202522] leading-relaxed">
                    <p className="font-semibold mb-0.5">Pending analysis record</p>
                    <p className="text-[#777970]">
                      This claim was stored before live evidence retrieval finished. Run a
                      new investigation to generate a full cited report.
                    </p>
                  </div>
                </div>
                <Link
                  to="/investigate"
                  className="px-4 py-2 rounded-md bg-[#245B49] hover:bg-[#1B4739] text-[#FFFEFA] text-[13px] font-semibold transition-colors whitespace-nowrap shrink-0 self-start sm:self-center"
                >
                  Start another investigation
                </Link>
              </section>
            ) : (
              <section className="space-y-8">
                <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-4 pb-4 border-b border-[#DEDCD3]">
                  <div className="space-y-1">
                    <p className="font-mono text-[11px] text-[#245B49]">
                      Retrieved source record
                    </p>
                    <h2 className="font-serif text-[26px] sm:text-[30px] font-normal text-[#202522]">
                      Evidence breakdown
                    </h2>
                  </div>

                  <div
                    className="flex flex-wrap items-center gap-1 p-1 rounded-md bg-[#FFFEFA] border border-[#DEDCD3] self-start"
                    role="tablist"
                    aria-label="Filter evidence classification"
                  >
                    <button
                      type="button"
                      role="tab"
                      aria-selected={activeFilter === 'all'}
                      onClick={() => setActiveFilter('all')}
                      className={`px-3 py-1.5 text-[12px] font-medium rounded transition-colors whitespace-nowrap cursor-pointer ${
                        activeFilter === 'all'
                          ? 'bg-[#245B49] text-[#FFFEFA]'
                          : 'text-[#777970] hover:text-[#202522]'
                      }`}
                    >
                      All (<span className="font-mono tabular-nums">{totalSources}</span>)
                    </button>
                    {EVIDENCE_SECTIONS.map((section) => {
                      const count = groupedEvidence[section.key].length;
                      if (section.key === 'insufficient' && count === 0) return null;
                      return (
                        <button
                          key={section.key}
                          type="button"
                          role="tab"
                          aria-selected={activeFilter === section.key}
                          onClick={() => setActiveFilter(section.key)}
                          className={`px-3 py-1.5 text-[12px] font-medium rounded transition-colors whitespace-nowrap cursor-pointer ${
                            activeFilter === section.key
                              ? 'bg-[#245B49] text-[#FFFEFA]'
                              : 'text-[#777970] hover:text-[#202522]'
                          }`}
                        >
                          {section.title.replace(' evidence', '')} (
                          <span className="font-mono tabular-nums">{count}</span>)
                        </button>
                      );
                    })}
                  </div>
                </div>

                <div className="space-y-10">
                  {visibleSections.map((section) => {
                    const SectionIcon = section.icon;
                    const items = groupedEvidence[section.key];
                    return (
                      <section key={section.key} className="space-y-4">
                        <div
                          className={`rounded-md border px-4 py-3 flex items-center justify-between gap-3 ${section.headerClasses}`}
                        >
                          <div className="flex items-center gap-2.5">
                            <SectionIcon className="w-4 h-4 shrink-0" aria-hidden="true" />
                            <h3 className="font-serif text-[21px] font-medium">
                              <span className="font-mono text-[13px] mr-2 opacity-80">
                                {section.letter}.
                              </span>
                              {section.title}
                            </h3>
                          </div>
                          <span className="text-[12px] font-mono tabular-nums">
                            {items.length} {items.length === 1 ? 'source' : 'sources'}
                          </span>
                        </div>

                        {items.length === 0 ? (
                          <div className="rounded-md border border-dashed border-[#C9C5B9] bg-[#FFFEFA]/60 px-5 py-4 text-[14px] text-[#777970]">
                            {section.emptyText}
                          </div>
                        ) : (
                          <div className="space-y-4">
                            {items.map((item, idx) => (
                              <EvidenceCard key={item.id} item={item} index={idx} />
                            ))}
                          </div>
                        )}
                      </section>
                    );
                  })}
                </div>
              </section>
            )}

            {investigation.limitations?.length ? (
              <section className="rounded-lg bg-[#FFFEFA] border border-[#DEDCD3] p-6 sm:p-8 space-y-4">
                <div className="space-y-1 pb-3 border-b border-[#DEDCD3]">
                  <p className="font-mono text-[11px] text-[#777970]">
                    Scope &amp; evidentiary gaps
                  </p>
                  <h2 className="font-serif text-2xl font-normal text-[#202522]">
                    What this investigation cannot establish
                  </h2>
                </div>
                <ul className="space-y-2.5 text-[14.5px] text-[#202522] list-disc pl-5 leading-relaxed max-w-prose">
                  {investigation.limitations.map((item, idx) => (
                    <li key={idx}>{item}</li>
                  ))}
                </ul>
              </section>
            ) : null}

            <footer className="pt-6 border-t border-[#DEDCD3] flex flex-wrap items-center justify-between gap-4">
              <div className="flex flex-wrap items-center gap-3">
                <Link
                  to="/history"
                  className="inline-flex items-center gap-1.5 px-4 py-2 rounded-md border border-[#DEDCD3] bg-[#FFFEFA] hover:bg-[#EFECE3] text-[13px] font-medium text-[#202522] transition-colors whitespace-nowrap"
                >
                  <ArrowLeft className="w-3.5 h-3.5" aria-hidden="true" />
                  <span>Back to history</span>
                </Link>

                <Link
                  to="/investigate"
                  className="inline-flex items-center gap-1.5 px-4 py-2 rounded-md bg-[#245B49] hover:bg-[#1B4739] text-[#FFFEFA] text-[13px] font-semibold transition-colors whitespace-nowrap"
                >
                  <PlusCircle className="w-3.5 h-3.5" aria-hidden="true" />
                  <span>Start another investigation</span>
                </Link>
              </div>

              <button
                type="button"
                onClick={() => setConfirmOpen(true)}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-md border border-[#DEDCD3] bg-[#FFFEFA] hover:border-[#D8B4AD] hover:text-[#8F352E] text-[13px] font-medium text-[#777970] transition-colors cursor-pointer whitespace-nowrap"
              >
                <Trash2 className="w-3.5 h-3.5" aria-hidden="true" />
                <span>Delete investigation</span>
              </button>
            </footer>
          </article>
        ) : null}

        <ConfirmDialog
          open={confirmOpen}
          title="Delete investigation report"
          description="This permanently removes this investigation report and all of its stored evidence records."
          confirmLabel="Delete investigation"
          loading={deleting}
          onConfirm={handleDeleteReport}
          onCancel={() => setConfirmOpen(false)}
        />
      </PageTransition>
    </AppShell>
  );
}
