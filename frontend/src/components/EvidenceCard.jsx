import { useEffect, useState } from 'react';
import { AnimatePresence, motion } from 'motion/react';
import {
  AlertCircle,
  Check,
  CheckCircle2,
  ChevronDown,
  Copy,
  ExternalLink,
  HelpCircle,
  Info,
  XCircle,
} from 'lucide-react';
import { EDITORIAL_EASE } from './MotionPrimitives.jsx';
import { formatSourceTier, getSafeHttpUrl } from '../utils/formatters.js';

const CLASSIFICATION_META = {
  supports: {
    label: 'Supports claim',
    icon: CheckCircle2,
    badgeClasses:
      'text-[var(--rc-support-ink)] bg-[var(--rc-support-bg)] border-[var(--rc-support-border)]',
    surfaceTint:
      'bg-[var(--rc-support-tint)] border-[var(--rc-border)] dark:border-[var(--rc-support-border)]',
  },
  contradicts: {
    label: 'Contradicts claim',
    icon: XCircle,
    badgeClasses:
      'text-[var(--rc-contradict-ink)] bg-[var(--rc-contradict-bg)] border-[var(--rc-contradict-border)]',
    surfaceTint:
      'bg-[var(--rc-contradict-tint)] border-[var(--rc-border)] dark:border-[var(--rc-contradict-border)]',
  },
  contextual: {
    label: 'Contextual',
    icon: Info,
    badgeClasses:
      'text-[var(--rc-context-ink)] bg-[var(--rc-context-bg)] border-[var(--rc-context-border)]',
    surfaceTint:
      'bg-[var(--rc-context-tint)] border-[var(--rc-border)] dark:border-[var(--rc-context-border)]',
  },
  insufficient: {
    label: 'Insufficient',
    icon: HelpCircle,
    badgeClasses:
      'text-[var(--rc-neutral-ink)] bg-[var(--rc-neutral-bg)] border-[var(--rc-neutral-border)]',
    surfaceTint:
      'bg-[var(--rc-recessed-solid)] border-[var(--rc-border)]',
  },
};

function getDisplayPublisher(publisher, safeUrl) {
  if (publisher && publisher.trim()) {
    return publisher.trim();
  }
  if (safeUrl) {
    try {
      return new URL(safeUrl).hostname.replace(/^www\./, '');
    } catch {
      return 'External source';
    }
  }
  return 'External source';
}

function getCompactUrlLabel(safeUrl) {
  if (!safeUrl) return '';
  try {
    const parsed = new URL(safeUrl);
    const host = parsed.hostname.replace(/^www\./, '');
    const path = parsed.pathname === '/' ? '' : parsed.pathname;
    return `${host}${path}`;
  } catch {
    return safeUrl;
  }
}

export default function EvidenceCard({ item, index = 0, expandSignal = null }) {
  const [expanded, setExpanded] = useState(true);
  const [copiedUrl, setCopiedUrl] = useState(false);

  useEffect(() => {
    if (expandSignal && typeof expandSignal.expanded === 'boolean') {
      setExpanded(expandSignal.expanded);
    }
  }, [expandSignal]);

  const safeUrl = getSafeHttpUrl(item?.url);
  const publisher = getDisplayPublisher(item?.publisher, safeUrl);
  const compactUrl = getCompactUrlLabel(safeUrl);
  const tierLabel = formatSourceTier(item?.source_tier);
  const meta = CLASSIFICATION_META[item?.classification] || {
    label: item?.classification || 'Unclassified',
    icon: AlertCircle,
    badgeClasses:
      'text-[var(--rc-neutral-ink)] bg-[var(--rc-neutral-bg)] border-[var(--rc-neutral-border)]',
    surfaceTint:
      'bg-[var(--rc-recessed-solid)] border-[var(--rc-border)]',
  };
  const ClassificationIcon = meta.icon;

  const handleCopyUrl = async () => {
    if (!safeUrl || !navigator?.clipboard?.writeText) return;
    try {
      await navigator.clipboard.writeText(safeUrl);
      setCopiedUrl(true);
      setTimeout(() => setCopiedUrl(false), 1600);
    } catch {
      // Clipboard write unavailable in non-secure contexts
    }
  };

  return (
    <motion.article
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.22, delay: Math.min(index * 0.04, 0.24), ease: EDITORIAL_EASE }}
      className="rounded-lg bg-[var(--rc-surface)] border border-[var(--rc-border)] hover:border-[var(--rc-border-hover)] shadow-[var(--rc-shadow-card)] transition-colors"
    >
      <div className="p-5 sm:p-6">
        <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
          <div className="min-w-0 flex-1 space-y-1.5">
            <div className="flex flex-wrap items-center gap-2 text-[11px] font-mono text-[var(--rc-ink-secondary)]">
              <span className="text-[var(--rc-ink)] font-medium">{publisher}</span>
              {item?.published_at ? (
                <>
                  <span aria-hidden="true">·</span>
                  <span className="tabular-nums">{item.published_at}</span>
                </>
              ) : null}
              {tierLabel ? (
                <>
                  <span aria-hidden="true">·</span>
                  <span
                    className={
                      item?.source_tier === 'low_confidence'
                        ? 'text-[var(--rc-contradict-ink)]'
                        : 'text-[var(--rc-accent)]'
                    }
                  >
                    {tierLabel}
                  </span>
                </>
              ) : null}
            </div>

            <h4 className="font-serif text-[19px] font-medium text-[var(--rc-ink)] leading-snug">
              {item?.title || 'Untitled source'}
            </h4>
          </div>

          <div className="flex items-center gap-2 self-start shrink-0">
            <span
              className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-sm border text-[11px] font-mono font-medium whitespace-nowrap ${meta.badgeClasses}`}
            >
              <ClassificationIcon className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
              <span>{meta.label}</span>
            </span>

            <button
              type="button"
              data-no-print="true"
              onClick={() => setExpanded((prev) => !prev)}
              aria-expanded={expanded}
              aria-label={expanded ? 'Collapse evidence details' : 'Expand evidence details'}
              className="p-1.5 rounded-md border border-[var(--rc-border)] bg-[var(--rc-btn-soft-bg)] hover:bg-[var(--rc-btn-soft-hover)] text-[var(--rc-ink)] transition-colors cursor-pointer"
            >
              <ChevronDown
                className={`w-3.5 h-3.5 transition-transform duration-200 ${
                  expanded ? 'rotate-180' : ''
                }`}
              />
            </button>
          </div>
        </div>

        <AnimatePresence initial={false}>
          {expanded ? (
            <motion.div
              key="details"
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: 0.2, ease: EDITORIAL_EASE }}
              className="overflow-hidden"
            >
              <div className="pt-4 mt-4 border-t border-[var(--rc-border)] space-y-4">
                {item?.extracted_text ? (
                  <blockquote
                    className={`rounded-md border px-4 py-3.5 text-[14px] text-[var(--rc-ink-prose)] leading-relaxed ${meta.surfaceTint}`}
                  >
                    &ldquo;{item.extracted_text}&rdquo;
                  </blockquote>
                ) : null}

                {item?.explanation ? (
                  <div className="text-[14px] text-[var(--rc-ink-prose)] leading-relaxed max-w-prose">
                    <span className="font-mono text-[11px] text-[var(--rc-ink-secondary)] mr-2">
                      Analysis:
                    </span>
                    <span>{item.explanation}</span>
                  </div>
                ) : null}

                <div className="pt-3 border-t border-[var(--rc-border-subtle)] flex flex-wrap items-center justify-between gap-3">
                  {safeUrl ? (
                    <>
                      <span
                        title={safeUrl}
                        className="text-[11px] font-mono text-[var(--rc-ink-secondary)] truncate max-w-full sm:max-w-md"
                      >
                        {compactUrl}
                      </span>
                      <div data-no-print="true" className="flex items-center gap-2 shrink-0">
                        <button
                          type="button"
                          onClick={handleCopyUrl}
                          className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-md border border-[var(--rc-border)] bg-[var(--rc-btn-sec-bg)] hover:bg-[var(--rc-btn-sec-hover)] text-[12px] font-medium text-[var(--rc-ink-secondary)] hover:text-[var(--rc-ink)] transition-colors whitespace-nowrap cursor-pointer"
                        >
                          {copiedUrl ? (
                            <>
                              <Check className="w-3.5 h-3.5 text-[var(--rc-support-ink)]" aria-hidden="true" />
                              <span className="text-[var(--rc-support-ink)]">Copied link</span>
                            </>
                          ) : (
                            <>
                              <Copy className="w-3.5 h-3.5" aria-hidden="true" />
                              <span>Copy link</span>
                            </>
                          )}
                        </button>
                        <a
                          href={safeUrl}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md border border-[var(--rc-border)] bg-[var(--rc-btn-soft-bg)] hover:bg-[var(--rc-btn-soft-hover)] text-[12px] font-medium text-[var(--rc-accent)] transition-colors whitespace-nowrap shrink-0"
                        >
                          <span>View original source</span>
                          <ExternalLink className="w-3.5 h-3.5" aria-hidden="true" />
                        </a>
                      </div>
                    </>
                  ) : (
                    <span className="text-[12px] font-mono text-[var(--rc-ink-secondary)]">
                      Valid external source link unavailable
                    </span>
                  )}
                </div>
              </div>
            </motion.div>
          ) : null}
        </AnimatePresence>
      </div>
    </motion.article>
  );
}
