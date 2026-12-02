import { useEffect, useState } from 'react';
import { motion } from 'motion/react';
import { Check, Loader2 } from 'lucide-react';
import { EDITORIAL_EASE } from './MotionPrimitives.jsx';

const STAGES = [
  {
    code: '01',
    title: 'Understanding the submitted claim.',
    detail: 'Normalizing claim wording and preparing retrieval terms.',
  },
  {
    code: '02',
    title: 'Searching relevant sources.',
    detail: 'Querying live web search results and deduplicating URLs.',
  },
  {
    code: '03',
    title: 'Comparing retrieved evidence.',
    detail: 'Evaluating snippets for supporting, contradicting, and contextual context.',
  },
  {
    code: '04',
    title: 'Preparing the investigation report.',
    detail: 'Verifying source citations against retrieved URLs and compiling limitations.',
  },
];

export default function InvestigationProgressTimeline({ claim }) {
  const [activeIndex, setActiveIndex] = useState(0);

  useEffect(() => {
    const t1 = setTimeout(() => setActiveIndex(1), 1100);
    const t2 = setTimeout(() => setActiveIndex(2), 4200);
    const t3 = setTimeout(() => setActiveIndex(3), 8500);

    return () => {
      clearTimeout(t1);
      clearTimeout(t2);
      clearTimeout(t3);
    };
  }, []);

  const progressRatio = (activeIndex + 1) / STAGES.length;

  return (
    <motion.section
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25, ease: EDITORIAL_EASE }}
      aria-live="polite"
      className="rounded-lg bg-[#FFFEFA] border border-[#DEDCD3] dark:bg-[var(--rc-surface)] dark:border-[var(--rc-border)] dark:shadow-[var(--rc-shadow-card)] p-6 sm:p-8 space-y-6"
    >
      <div className="pb-5 border-b border-[#DEDCD3] dark:border-[var(--rc-border)] space-y-2">
        <p className="text-[11px] font-mono text-[#245B49] dark:text-[var(--rc-accent)] tracking-[0.04em]">
          Investigation in progress
        </p>
        <h2 className="font-serif text-2xl font-medium text-[#202522] dark:text-[var(--rc-ink)] leading-snug">
          Examining sources for your claim
        </h2>
        {claim ? (
          <p className="text-[14px] text-[#777970] dark:text-[var(--rc-ink-secondary)] leading-relaxed line-clamp-2">
            &ldquo;{claim}&rdquo;
          </p>
        ) : null}
      </div>

      <div className="relative pl-8">
        <div
          className="absolute left-[11px] top-2 bottom-2 w-px bg-[#DEDCD3] dark:bg-[var(--rc-border)]"
          aria-hidden="true"
        />
        <motion.div
          className="absolute left-[11px] top-2 bottom-2 w-px bg-[#245B49] dark:bg-[var(--rc-accent)] origin-top"
          initial={{ scaleY: 0.15 }}
          animate={{ scaleY: progressRatio }}
          transition={{ duration: 0.45, ease: EDITORIAL_EASE }}
          aria-hidden="true"
        />

        <ol className="space-y-6">
          {STAGES.map((stage, index) => {
            const completed = index < activeIndex;
            const current = index === activeIndex;

            return (
              <motion.li
                key={stage.code}
                initial={{ opacity: 0.55 }}
                animate={{ opacity: index <= activeIndex ? 1 : 0.55 }}
                transition={{ duration: 0.25 }}
                className="relative"
              >
                <span
                  className={`absolute -left-8 top-0.5 w-[23px] h-[23px] rounded-full border flex items-center justify-center transition-colors ${
                    completed
                      ? 'bg-[#245B49] border-[#245B49] text-[#FFFEFA] dark:bg-[var(--rc-cta-bg)] dark:border-[var(--rc-accent)] dark:text-[var(--rc-cta-ink)]'
                      : current
                      ? 'bg-[#FFFEFA] border-[#245B49] text-[#245B49] dark:bg-[var(--rc-surface)] dark:border-[var(--rc-accent)] dark:text-[var(--rc-accent)]'
                      : 'bg-[#F5F2EA] border-[#DEDCD3] text-[#777970] dark:bg-[var(--rc-recessed)] dark:border-[var(--rc-border)] dark:text-[var(--rc-ink-muted)]'
                  }`}
                  aria-hidden="true"
                >
                  {completed ? (
                    <Check className="w-3 h-3" />
                  ) : current ? (
                    <Loader2 className="w-3 h-3 animate-spin" />
                  ) : (
                    <span className="w-1.5 h-1.5 rounded-full bg-[#C9C5B9] dark:bg-[var(--rc-ink-muted)]" />
                  )}
                </span>

                <div className="space-y-1">
                  <p
                    className={`text-[14px] font-medium transition-colors ${
                      index <= activeIndex ? 'text-[#202522] dark:text-[var(--rc-ink)]' : 'text-[#777970] dark:text-[var(--rc-ink-secondary)]'
                    }`}
                  >
                    <span className="font-mono text-[12px] text-[#777970] dark:text-[var(--rc-ink-secondary)] mr-2 tabular-nums">
                      {stage.code} —
                    </span>
                    {stage.title}
                  </p>
                  <p className="text-[12px] text-[#777970] dark:text-[var(--rc-ink-secondary)] leading-relaxed">
                    {stage.detail}
                  </p>
                </div>
              </motion.li>
            );
          })}
        </ol>
      </div>

      <p className="pt-4 border-t border-[#DEDCD3] dark:border-[var(--rc-border)] text-[12px] font-mono text-[#777970] dark:text-[var(--rc-ink-secondary)]">
        Progress steps reflect estimated stages while sources are retrieved and reviewed.
      </p>
    </motion.section>
  );
}
