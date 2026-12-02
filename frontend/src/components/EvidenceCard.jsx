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
import { getSafeHttpUrl } from '../utils/formatters.js';

const CLASSIFICATION_META = {
  supports: {
    label: 'Supports claim',
    icon: CheckCircle2,
    badgeClasses: 'text-[#1D4A3B] bg-[#DCE9DF] border-[#B7D2BF] dark:text-[var(--rc-support-ink)] dark:bg-[var(--rc-support-bg)] dark:border-[var(--rc-support-border)]',
    surfaceTint: 'bg-[#DCE9DF]/25',
  },
  contradicts: {
    label: 'Contradicts claim',
    icon: XCircle,
    badgeClasses: 'text-[#6E2924] bg-[#F1DEDA] border-[#DEC0B9] dark:text-[var(--rc-contradict-ink)] dark:bg-[var(--rc-contradict-bg)] dark:border-[var(--rc-contradict-border)]',
    surfaceTint: 'bg-[#F1DEDA]/30',
  },
  contextual: {
    label: 'Contextual',
    icon: Info,
    badgeClasses: 'text-[#5C491F] bg-[#F2E8CE] border-[#DFCFA3] dark:text-[var(--rc-context-ink)] dark:bg-[var(--rc-context-bg)] dark:border-[var(--rc-context-border)]',
    surfaceTint: 'bg-[#F2E8CE]/30',
  },
  insufficient: {
    label: 'Insufficient',
    icon: HelpCircle,
    badgeClasses: 'text-[#4D504A] bg-[#EFECE3] border-[#DEDCD3] dark:text-[var(--rc-neutral-ink)] dark:bg-[var(--rc-neutral-bg)] dark:border-[var(--rc-neutral-border)]',
    surfaceTint: 'bg-[#F5F2EA]',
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
  const meta = CLASSIFICATION_META[item?.classification] || {
    label: item?.classification || 'Unclassified',
    icon: AlertCircle,
    badgeClasses: 'text-[#4D504A] bg-[#EFECE3] border-[#DEDCD3] dark:text-[var(--rc-neutral-ink)] dark:bg-[var(--rc-neutral-bg)] dark:border-[var(--rc-neutral-border)]',
    surfaceTint: 'bg-[#F5F2EA]',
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
      className="rounded-lg bg-[#FFFEFA] border border-[#DEDCD3] hover:border-[#C2BFB3] dark:bg-[var(--rc-surface)] dark:border-[var(--rc-border)] dark:hover:border-[var(--rc-border-strong)] dark:shadow-[var(--rc-shadow-card)] transition-colors"
    >
      <div className="p-5 sm:p-6">
        <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
          <div className="min-w-0 flex-1 space-y-1.5">
            <div className="flex flex-wrap items-center gap-2 text-[11px] font-mono text-[#777970] dark:text-[var(--rc-ink-secondary)]">
              <span className="text-[#202522] dark:text-[var(--rc-ink)] font-medium">{publisher}</span>
              {item?.published_at ? (
                <>
                  <span aria-hidden="true">·</span>
                  <span className="tabular-nums">{item.published_at}</span>
                </>
              ) : null}
            </div>

            <h4 className="font-serif text-[19px] font-medium text-[#202522] dark:text-[var(--rc-ink)] leading-snug">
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
              className="p-1.5 rounded-md border border-[#DEDCD3] bg-[#F5F2EA] hover:bg-[#EFECE3] text-[#202522] dark:border-[var(--rc-border)] dark:bg-[var(--rc-elevated)] dark:hover:bg-[var(--rc-elevated-hover)] dark:text-[var(--rc-ink)] transition-colors cursor-pointer"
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
              <div className="pt-4 mt-4 border-t border-[#DEDCD3] dark:border-[var(--rc-border)] space-y-4">
                {item?.extracted_text ? (
                  <blockquote
                    className={`rounded-md border border-[#DEDCD3] px-4 py-3.5 text-[14px] text-[#202522] leading-relaxed ${meta.surfaceTint}`}
                  >
                    &ldquo;{item.extracted_text}&rdquo;
                  </blockquote>
                ) : null}

                {item?.explanation ? (
                  <div className="text-[14px] text-[#202522] dark:text-[var(--rc-ink-prose)] leading-relaxed max-w-prose">
                    <span className="font-mono text-[11px] text-[#777970] dark:text-[var(--rc-ink-secondary)] mr-2">
                      Analysis:
                    </span>
                    <span>{item.explanation}</span>
                  </div>
                ) : null}

                <div className="pt-3 border-t border-[#DEDCD3]/75 dark:border-[var(--rc-border)] flex flex-wrap items-center justify-between gap-3">
                  {safeUrl ? (
                    <>
                      <span
                        title={safeUrl}
                        className="text-[11px] font-mono text-[#777970] dark:text-[var(--rc-ink-secondary)] truncate max-w-full sm:max-w-md"
                      >
                        {compactUrl}
                      </span>
                      <div data-no-print="true" className="flex items-center gap-2 shrink-0">
                        <button
                          type="button"
                          onClick={handleCopyUrl}
                          className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-md border border-[#DEDCD3] bg-[#FFFEFA] hover:bg-[#EFECE3] text-[12px] font-medium text-[#777970] hover:text-[#202522] dark:border-[var(--rc-border)] dark:bg-[var(--rc-elevated)] dark:hover:bg-[var(--rc-elevated-hover)] dark:text-[var(--rc-ink-secondary)] dark:hover:text-[var(--rc-ink)] transition-colors whitespace-nowrap cursor-pointer"
                        >
                          {copiedUrl ? (
                            <>
                              <Check className="w-3.5 h-3.5 text-[#245B49] dark:text-[var(--rc-support-ink)]" aria-hidden="true" />
                              <span className="text-[#245B49] dark:text-[var(--rc-support-ink)]">Copied link</span>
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
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md border border-[#DEDCD3] bg-[#F5F2EA] hover:bg-[#EFECE3] text-[12px] font-medium text-[#245B49] dark:border-[var(--rc-border)] dark:bg-[var(--rc-elevated)] dark:hover:bg-[var(--rc-elevated-hover)] dark:text-[var(--rc-accent)] transition-colors whitespace-nowrap shrink-0"
                        >
                          <span>View original source</span>
                          <ExternalLink className="w-3.5 h-3.5" aria-hidden="true" />
                        </a>
                      </div>
                    </>
                  ) : (
                    <span className="text-[12px] font-mono text-[#777970] dark:text-[var(--rc-ink-secondary)]">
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

