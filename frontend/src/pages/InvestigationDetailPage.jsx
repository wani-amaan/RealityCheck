import { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  Check,
  CheckCircle2,
  ChevronsDownUp,
  Clock,
  Copy,
  HelpCircle,
  Info,
  PlusCircle,
  Printer,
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
    headerClasses:
      'bg-[var(--rc-support-header-bg)] border-[var(--rc-support-header-border)] text-[var(--rc-support-ink)]',
  },
  {
    key: 'contradicts',
    letter: 'B',
    title: 'Contradicting evidence',
    emptyText: 'No retrieved sources directly contradicted this claim.',
    icon: XCircle,
    headerClasses:
      'bg-[var(--rc-contradict-header-bg)] border-[var(--rc-contradict-header-border)] text-[var(--rc-contradict-ink)]',
  },
  {
    key: 'contextual',
    letter: 'C',
    title: 'Contextual evidence',
    emptyText: 'No retrieved sources were categorized solely as background context.',
    icon: Info,
    headerClasses:
      'bg-[var(--rc-context-header-bg)] border-[var(--rc-context-header-border)] text-[var(--rc-context-ink)]',
  },
  {
    key: 'insufficient',
    letter: 'D',
    title: 'Insufficient evidence',
    emptyText: 'No retrieved sources were marked as insufficient or inconclusive.',
    icon: HelpCircle,
    headerClasses:
      'bg-[var(--rc-neutral-bg)] border-[var(--rc-neutral-border)] text-[var(--rc-neutral-ink)]',
  },
];

export default function InvestigationDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [investigation, setInvestigation] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [activeFilter, setActiveFilter] = useState('all');
  const [expandSignal, setExpandSignal] = useState(null);
  const [copiedBrief, setCopiedBrief] = useState(false);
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
    return EVIDENCE_SECTIONS.filter(
      (section) =>
        section.key !== 'insufficient' || groupedEvidence.insufficient.length > 0
    );
  }, [activeFilter, groupedEvidence.insufficient.length]);

  const allExpanded = expandSignal ? expandSignal.expanded : true;

  const handleToggleExpandAll = () => {
    setExpandSignal((prev) => ({
      expanded: prev ? !prev.expanded : false,
      seq: (prev?.seq || 0) + 1,
    }));
  };

  const handleCopyBrief = async () => {
    if (!investigation || !navigator?.clipboard?.writeText) return;
    const lines = [
      `REALITYCHECK INVESTIGATION #${investigation.id}`,
      `Claim: "${investigation.original_claim}"`,
      `Assessment: ${investigation.assessment || 'Insufficient evidence'}`,
      `Date: ${formatDateTime(investigation.created_at)}`,
      '',
      'Summary:',
      investigation.summary || '',
    ];
    if (investigation.limitations?.length) {
      lines.push('', 'Limitations:');
      for (const lim of investigation.limitations) {
        lines.push(`- ${lim}`);
      }
    }
    if (investigation.evidence_items?.length) {
      lines.push('', 'Cited Sources:');
      for (const ev of investigation.evidence_items) {
        lines.push(
          `- [${ev.classification}] ${ev.title || ev.publisher || 'Source'} (${ev.url})`
        );
      }
    }
    try {
      await navigator.clipboard.writeText(lines.join('\n'));
      setCopiedBrief(true);
      setTimeout(() => setCopiedBrief(false), 1800);
    } catch {
      // Clipboard write unavailable in non-secure contexts
    }
  };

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
        <div
          data-no-print="true"
          className="flex flex-wrap items-center justify-between gap-3"
        >
          <Link
            to="/history"
            className="inline-flex items-center gap-1.5 text-[13px] font-medium text-[var(--rc-ink-secondary)] hover:text-[var(--rc-ink)] transition-colors whitespace-nowrap"
          >
            <ArrowLeft className="w-4 h-4" aria-hidden="true" />
            <span>Back to history</span>
          </Link>

          {investigation ? (
            <div className="flex flex-wrap items-center gap-2.5">
              <button
                type="button"
                onClick={handleCopyBrief}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-md border border-[var(--rc-border)] bg-[var(--rc-btn-sec-bg)] hover:bg-[var(--rc-btn-sec-hover)] text-[12px] font-medium text-[var(--rc-ink)] transition-colors cursor-pointer whitespace-nowrap"
              >
                {copiedBrief ? (
                  <>
                    <Check className="w-3.5 h-3.5 text-[var(--rc-support-ink)]" aria-hidden="true" />
                    <span className="text-[var(--rc-support-ink)]">Copied brief</span>
                  </>
                ) : (
                  <>
                    <Copy className="w-3.5 h-3.5 text-[var(--rc-ink-secondary)]" aria-hidden="true" />
                    <span>Copy brief</span>
                  </>
                )}
              </button>

              <button
                type="button"
                onClick={() => window.print()}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-md border border-[var(--rc-border)] bg-[var(--rc-btn-sec-bg)] hover:bg-[var(--rc-btn-sec-hover)] text-[12px] font-medium text-[var(--rc-ink)] transition-colors cursor-pointer whitespace-nowrap"
              >
                <Printer className="w-3.5 h-3.5 text-[var(--rc-ink-secondary)]" aria-hidden="true" />
                <span>Print dossier</span>
              </button>

              <Link
                to="/investigate"
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-md border border-[var(--rc-border)] bg-[var(--rc-btn-sec-bg)] hover:bg-[var(--rc-btn-sec-hover)] text-[12px] font-medium text-[var(--rc-ink)] transition-colors whitespace-nowrap"
              >
                <PlusCircle className="w-3.5 h-3.5 text-[var(--rc-accent)]" aria-hidden="true" />
                <span>Start another investigation</span>
              </Link>

              <button
                type="button"
                onClick={() => setConfirmOpen(true)}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-md border border-[var(--rc-border)] bg-[var(--rc-btn-sec-bg)] hover:border-[var(--rc-contradict-alert-border)] hover:text-[var(--rc-contradict-icon)] dark:hover:text-[var(--rc-contradict-ink)] text-[12px] font-medium text-[var(--rc-ink-secondary)] transition-colors cursor-pointer whitespace-nowrap"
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
          <div className="rounded-lg bg-[var(--rc-surface)] border border-[var(--rc-border)] shadow-[var(--rc-shadow-card)] p-12 flex justify-center">
            <LoadingSpinner label="Loading investigation report..." />
          </div>
        ) : error ? (
          <ErrorMessage title="Report unavailable" message={error} />
        ) : investigation ? (
          <article className="space-y-10">
            <header className="rounded-lg bg-[var(--rc-surface)] border border-[var(--rc-border)] shadow-[var(--rc-shadow-elevated)] p-6 sm:p-8 space-y-6">
              <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-[var(--rc-border)]">
                <div className="flex flex-wrap items-center gap-2 text-[11px] font-mono text-[var(--rc-ink-secondary)] tabular-nums">
                  <span className="text-[var(--rc-accent)] font-medium">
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
                <p className="font-mono text-[11px] text-[var(--rc-ink-secondary)]">
                  Claim examined
                </p>
                <h1 className="font-serif text-[28px] sm:text-[38px] font-normal tracking-[-0.02em] text-[var(--rc-ink)] leading-[1.15] text-balance">
                  &ldquo;{investigation.original_claim}&rdquo;
                </h1>
              </div>

              <div className="rounded-md border border-[var(--rc-border)] bg-[var(--rc-recessed)] p-5 space-y-4">
                <div className="space-y-1.5">
                  <div className="flex items-center gap-2 text-[11px] font-mono text-[var(--rc-ink-secondary)]">
                    <Scale className="w-3.5 h-3.5 text-[var(--rc-accent)]" aria-hidden="true" />
                    <span>Overall assessment of retrieved evidence</span>
                  </div>
                  <p className="font-serif text-xl font-medium text-[var(--rc-ink)]">
                    {investigation.assessment}
                  </p>
                  <p className="text-[13px] text-[var(--rc-ink-secondary)] leading-relaxed max-w-2xl">
                    This classification reflects only the web snippets retrieved for this
                    investigation—not absolute truth or unretrieved primary studies.
                  </p>
                </div>

                {totalSources > 0 ? (
                  <div className="pt-3.5 border-t border-[var(--rc-border-subtle)] space-y-2.5">
                    <div
                      className="h-1.5 w-full rounded-sm overflow-hidden bg-[var(--rc-elevated)] flex"
                      role="img"
                      aria-label={`Retrieved evidence distribution across ${totalSources} sources`}
                    >
                      {[
                        { key: 'supports', color: 'bg-[var(--rc-support-bar)]' },
                        { key: 'contradicts', color: 'bg-[var(--rc-contradict-bar)]' },
                        { key: 'contextual', color: 'bg-[var(--rc-context-bar)]' },
                        { key: 'insufficient', color: 'bg-[var(--rc-neutral-bar)]' },
                      ].map((seg) => {
                        const count = groupedEvidence[seg.key].length;
                        if (!count) return null;
                        return (
                          <button
                            key={seg.key}
                            type="button"
                            onClick={() => setActiveFilter(seg.key)}
                            style={{ width: `${(count / totalSources) * 100}%` }}
                            title={`Filter ${seg.key} (${count})`}
                            className={`h-full ${seg.color} hover:opacity-85 transition-opacity cursor-pointer`}
                          />
                        );
                      })}
                    </div>

                    <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[11.5px] font-mono tabular-nums text-[var(--rc-ink-secondary)]">
                      <button
                        type="button"
                        onClick={() => setActiveFilter('supports')}
                        className="hover:text-[var(--rc-support-ink)] transition-colors cursor-pointer"
                      >
                        Supporting {groupedEvidence.supports.length}
                      </button>
                      <span aria-hidden="true">·</span>
                      <button
                        type="button"
                        onClick={() => setActiveFilter('contradicts')}
                        className="hover:text-[var(--rc-contradict-ink)] transition-colors cursor-pointer"
                      >
                        Contradicting {groupedEvidence.contradicts.length}
                      </button>
                      <span aria-hidden="true">·</span>
                      <button
                        type="button"
                        onClick={() => setActiveFilter('contextual')}
                        className="hover:text-[var(--rc-context-ink)] transition-colors cursor-pointer"
                      >
                        Contextual {groupedEvidence.contextual.length}
                      </button>
                      {groupedEvidence.insufficient.length > 0 ? (
                        <>
                          <span aria-hidden="true">·</span>
                          <button
                            type="button"
                            onClick={() => setActiveFilter('insufficient')}
                            className="hover:text-[var(--rc-ink)] transition-colors cursor-pointer"
                          >
                            Insufficient {groupedEvidence.insufficient.length}
                          </button>
                        </>
                      ) : null}
                    </div>
                  </div>
                ) : null}
              </div>

              <div className="pt-2 space-y-2">
                <h2 className="font-mono text-[11px] text-[var(--rc-ink-secondary)]">
                  Investigation summary
                </h2>
                <p className="text-[16px] text-[var(--rc-ink-prose)] leading-[1.75] max-w-[70ch] whitespace-pre-line">
                  {investigation.summary}
                </p>
              </div>
            </header>

            {investigation.status === 'pending' ? (
              <section className="rounded-lg bg-[var(--rc-surface)] border border-[var(--rc-border)] shadow-[var(--rc-shadow-card)] p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div className="flex items-start gap-3">
                  <Clock
                    className="w-5 h-5 text-[var(--rc-accent)] shrink-0 mt-0.5"
                    aria-hidden="true"
                  />
                  <div className="text-[14px] text-[var(--rc-ink)] leading-relaxed">
                    <p className="font-semibold mb-0.5">Pending analysis record</p>
                    <p className="text-[var(--rc-ink-secondary)]">
                      This claim was stored before live evidence retrieval finished. Run a
                      new investigation to generate a full cited report.
                    </p>
                  </div>
                </div>
                <Link
                  to="/investigate"
                  className="px-4 py-2 rounded-md bg-[var(--rc-cta-bg)] hover:bg-[var(--rc-cta-hover)] text-[var(--rc-cta-ink)] shadow-[var(--rc-shadow-cta)] text-[13px] font-semibold transition-colors whitespace-nowrap shrink-0 self-start sm:self-center"
                >
                  Start another investigation
                </Link>
              </section>
            ) : (
              <section className="space-y-8">
                <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-4 pb-4 border-b border-[var(--rc-border)]">
                  <div className="space-y-1">
                    <p className="font-mono text-[11px] text-[var(--rc-accent)]">
                      Retrieved source record
                    </p>
                    <h2 className="font-serif text-[26px] sm:text-[30px] font-normal text-[var(--rc-ink)]">
                      Evidence breakdown
                    </h2>
                  </div>

                  <div
                    data-no-print="true"
                    className="flex flex-wrap items-center gap-2 self-start"
                  >
                    <div
                      className="flex flex-wrap items-center gap-1 p-1 rounded-md bg-[var(--rc-surface)] border border-[var(--rc-border)]"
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
                            ? 'bg-[var(--rc-cta-bg)] text-[var(--rc-cta-ink)]'
                            : 'text-[var(--rc-ink-secondary)] hover:text-[var(--rc-ink)]'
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
                                ? 'bg-[var(--rc-cta-bg)] text-[var(--rc-cta-ink)]'
                                : 'text-[var(--rc-ink-secondary)] hover:text-[var(--rc-ink)]'
                            }`}
                          >
                            {section.title.replace(' evidence', '')} (
                            <span className="font-mono tabular-nums">{count}</span>)
                          </button>
                        );
                      })}
                    </div>

                    {totalSources > 0 ? (
                      <button
                        type="button"
                        onClick={handleToggleExpandAll}
                        className="inline-flex items-center gap-1.5 px-3 py-2 rounded-md border border-[var(--rc-border)] bg-[var(--rc-btn-sec-bg)] hover:bg-[var(--rc-btn-sec-hover)] text-[12px] font-medium text-[var(--rc-ink-secondary)] hover:text-[var(--rc-ink)] transition-colors whitespace-nowrap cursor-pointer"
                      >
                        <ChevronsDownUp className="w-3.5 h-3.5" aria-hidden="true" />
                        <span>{allExpanded ? 'Collapse all' : 'Expand all'}</span>
                      </button>
                    ) : null}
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
                          <div className="rounded-md border border-dashed border-[var(--rc-border-strong)] bg-[var(--rc-surface-dashed)] px-5 py-4 text-[14px] text-[var(--rc-ink-secondary)]">
                            {section.emptyText}
                          </div>
                        ) : (
                          <div className="space-y-4">
                            {items.map((item, idx) => (
                              <EvidenceCard
                                key={item.id}
                                item={item}
                                index={idx}
                                expandSignal={expandSignal}
                              />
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
              <section className="rounded-lg bg-[var(--rc-surface)] border border-[var(--rc-border)] shadow-[var(--rc-shadow-card)] p-6 sm:p-8 space-y-4">
                <div className="space-y-1 pb-3 border-b border-[var(--rc-border)]">
                  <p className="font-mono text-[11px] text-[var(--rc-ink-secondary)]">
                    Scope &amp; evidentiary gaps
                  </p>
                  <h2 className="font-serif text-2xl font-normal text-[var(--rc-ink)]">
                    What this investigation cannot establish
                  </h2>
                </div>
                <ul className="space-y-2.5 text-[14.5px] text-[var(--rc-ink-prose)] list-disc pl-5 leading-relaxed max-w-prose">
                  {investigation.limitations.map((item, idx) => (
                    <li key={idx}>{item}</li>
                  ))}
                </ul>
              </section>
            ) : null}

            <footer
              data-no-print="true"
              className="pt-6 border-t border-[var(--rc-border)] flex flex-wrap items-center justify-between gap-4"
            >
              <div className="flex flex-wrap items-center gap-3">
                <Link
                  to="/history"
                  className="inline-flex items-center gap-1.5 px-4 py-2 rounded-md border border-[var(--rc-border)] bg-[var(--rc-btn-sec-bg)] hover:bg-[var(--rc-btn-sec-hover)] text-[13px] font-medium text-[var(--rc-ink)] transition-colors whitespace-nowrap"
                >
                  <ArrowLeft className="w-3.5 h-3.5" aria-hidden="true" />
                  <span>Back to history</span>
                </Link>

                <Link
                  to="/investigate"
                  className="inline-flex items-center gap-1.5 px-4 py-2 rounded-md bg-[var(--rc-cta-bg)] hover:bg-[var(--rc-cta-hover)] text-[var(--rc-cta-ink)] shadow-[var(--rc-shadow-cta)] text-[13px] font-semibold transition-colors whitespace-nowrap"
                >
                  <PlusCircle className="w-3.5 h-3.5" aria-hidden="true" />
                  <span>Start another investigation</span>
                </Link>
              </div>

              <button
                type="button"
                onClick={() => setConfirmOpen(true)}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-md border border-[var(--rc-border)] bg-[var(--rc-btn-sec-bg)] hover:border-[var(--rc-contradict-alert-border)] hover:text-[var(--rc-contradict-icon)] dark:hover:text-[var(--rc-contradict-ink)] text-[13px] font-medium text-[var(--rc-ink-secondary)] transition-colors cursor-pointer whitespace-nowrap"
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
