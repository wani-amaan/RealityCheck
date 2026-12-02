import { useState } from 'react';
import { Link } from 'react-router-dom';
import { AnimatePresence, motion } from 'motion/react';
import {
  ArrowRight,
  CheckCircle2,
  ExternalLink,
  FileSearch,
  Scale,
  XCircle,
} from 'lucide-react';
import AssessmentBadge from '../components/AssessmentBadge.jsx';
import BrandMark from '../components/BrandMark.jsx';
import { EDITORIAL_EASE } from '../components/MotionPrimitives.jsx';
import Navbar from '../components/Navbar.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { getSafeHttpUrl } from '../utils/formatters.js';

const FOOTER_AUTHOR_NAME = import.meta.env.VITE_AUTHOR_NAME?.trim() || '';
const FOOTER_GITHUB_URL = getSafeHttpUrl(import.meta.env.VITE_GITHUB_URL?.trim() || '');

const SAMPLE_REPORTS = [
  {
    id: 'remote-work',
    tabLabel: 'Workplace Study',
    reportCode: 'SPECIMEN RC-104',
    category: 'Economics & Labor',
    claim: 'Does remote work improve employee productivity?',
    assessment: 'Mixed evidence',
    date: 'Illustrative preview',
    supporting: {
      publisher: 'Quarterly Journal of Economics',
      date: 'Published 2023',
      excerpt:
        'Controlled call-center and software field studies recorded output gains linked to fewer commute hours and quieter solo task environments.',
    },
    contradicting: {
      publisher: 'Nature Human Behaviour',
      date: 'Published 2022',
      excerpt:
        'Longitudinal firm communication logs showed narrower cross-team collaboration networks and slower onboarding for junior staff.',
    },
    contextualNote:
      'Measured productivity depends heavily on whether roles rely on independent output or spontaneous team coordination.',
  },
  {
    id: 'ev-lifecycle',
    tabLabel: 'Climate & Energy',
    reportCode: 'SPECIMEN RC-208',
    category: 'Climate & Energy',
    claim: 'Are electric vehicles better for the environment?',
    assessment: 'Strongly supported by retrieved evidence',
    date: 'Illustrative preview',
    supporting: {
      publisher: 'International Energy Agency',
      date: 'Published 2024',
      excerpt:
        'Lifecycle emissions analyses find battery-electric vehicles generate lower total greenhouse gas emissions over their driving lifetime across major global grids.',
    },
    contradicting: {
      publisher: 'European Environment Agency',
      date: 'Published 2023',
      excerpt:
        'Battery mineral extraction and manufacturing create higher upfront production emissions before the vehicle enters service.',
    },
    contextualNote:
      'Break-even mileage varies substantially based on regional electricity generation mix and battery chemistry.',
  },
  {
    id: 'social-media',
    tabLabel: 'Education',
    reportCode: 'SPECIMEN RC-312',
    category: 'Society & Education',
    claim: "Does social media affect students' academic performance?",
    assessment: 'Partially supported',
    date: 'Illustrative preview',
    supporting: {
      publisher: 'Educational Psychology Review',
      date: 'Published 2023',
      excerpt:
        'Meta-analyses report modest negative correlations between heavy late-night social feed use, sleep disruption, and homework completion.',
    },
    contradicting: {
      publisher: 'Journal of Computer Assisted Learning',
      date: 'Published 2022',
      excerpt:
        'Structured peer study groups and academic resource sharing platforms show neutral to positive associations with course engagement.',
    },
    contextualNote:
      'Self-reported screen duration does not distinguish passive scrolling from active academic collaboration.',
  },
];

const PROCESS_STEPS = [
  {
    number: '01',
    title: 'Frame a verifiable claim',
    body: 'Enter a specific factual statement, policy claim, or research question rather than an open-ended prompt.',
  },
  {
    number: '02',
    title: 'Retrieve external reporting and research',
    body: 'RealityCheck queries live web search sources, removes duplicate URLs, and records publisher metadata and publication dates.',
  },
  {
    number: '03',
    title: 'Separate supporting, contradicting, and contextual evidence',
    body: 'Retrieved passages are grouped by how they relate to the claim—each paired with a verified URL from the search results.',
  },
  {
    number: '04',
    title: 'Document what the evidence cannot settle',
    body: 'Every dossier lists explicit limitations and scope boundaries so readers see gaps alongside findings.',
  },
];

export default function LandingPage() {
  const { isAuthenticated } = useAuth();
  const [selectedId, setSelectedId] = useState(SAMPLE_REPORTS[0].id);

  const activeSample =
    SAMPLE_REPORTS.find((item) => item.id === selectedId) || SAMPLE_REPORTS[0];

  const primaryDestination = isAuthenticated ? '/investigate' : '/register';

  const handleExploreExample = () => {
    const nextIndex =
      (SAMPLE_REPORTS.findIndex((item) => item.id === selectedId) + 1) %
      SAMPLE_REPORTS.length;
    setSelectedId(SAMPLE_REPORTS[nextIndex].id);
    const el = document.getElementById('example-preview');
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  };

  return (
    <div className="min-h-screen bg-[#F5F2EA] text-[#202522] dark:bg-[var(--rc-bg)] dark:text-[var(--rc-ink)] flex flex-col">
      <Navbar />

      <main className="flex-1">
        <section className="max-w-6xl mx-auto px-5 sm:px-8 pt-12 pb-16 lg:pt-20 lg:pb-24">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 lg:gap-12 items-stretch">
            <motion.div
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.32, ease: EDITORIAL_EASE }}
              className="lg:col-span-6 flex flex-col justify-center"
            >
              <p className="font-mono text-[11px] tracking-[0.06em] text-[#245B49] dark:text-[var(--rc-accent)] mb-4">
                Don&apos;t Just Believe. Investigate.
              </p>

              <h1 className="font-serif text-[44px] sm:text-[58px] lg:text-[72px] font-normal tracking-[-0.025em] text-[#202522] dark:text-[var(--rc-ink)] leading-[1.03] text-balance mb-6">
                Every claim deserves a closer look.
              </h1>

              <p className="text-[16px] sm:text-[17px] text-[#777970] dark:text-[var(--rc-ink-secondary)] leading-[1.65] max-w-xl mb-8">
                Investigate the information behind the headlines. Compare evidence, examine
                sources and understand what the available research actually says.
              </p>

              <div className="flex flex-wrap items-center gap-3.5">
                <motion.div whileTap={{ scale: 0.985 }}>
                  <Link
                    to={primaryDestination}
                    className="inline-flex items-center gap-2 px-6 py-3 text-[14px] font-semibold rounded-md bg-[#245B49] hover:bg-[#1B4739] text-[#FFFEFA] dark:bg-[var(--rc-cta-bg)] dark:hover:bg-[var(--rc-cta-hover)] dark:text-[var(--rc-cta-ink)] dark:shadow-[var(--rc-shadow-cta)] transition-colors whitespace-nowrap shrink-0"
                  >
                    <span>Start an investigation</span>
                    <ArrowRight className="w-4 h-4" aria-hidden="true" />
                  </Link>
                </motion.div>

                <motion.button
                  type="button"
                  whileTap={{ scale: 0.985 }}
                  onClick={handleExploreExample}
                  className="inline-flex items-center gap-2 px-5 py-3 text-[14px] font-medium rounded-md border border-[#DEDCD3] bg-[#FFFEFA] hover:bg-[#EFECE3] text-[#202522] dark:border-[var(--rc-border)] dark:bg-[var(--rc-elevated)] dark:hover:bg-[var(--rc-elevated-hover)] dark:hover:border-[var(--rc-border-strong)] dark:text-[var(--rc-ink)] transition-colors whitespace-nowrap shrink-0 cursor-pointer"
                >
                  <FileSearch className="w-4 h-4 text-[#245B49] dark:text-[var(--rc-accent)]" aria-hidden="true" />
                  <span>Explore an example</span>
                </motion.button>
              </div>

              <div className="mt-10 pt-6 border-t border-[#DEDCD3] dark:border-[var(--rc-border)] flex flex-wrap items-center gap-x-6 gap-y-2 text-[12px] font-mono text-[#777970] dark:text-[var(--rc-ink-secondary)]">
                <span>Verified source URLs</span>
                <span aria-hidden="true">·</span>
                <span>Supporting vs. contradicting split</span>
                <span aria-hidden="true">·</span>
                <span>Explicit limitations</span>
              </div>
            </motion.div>

            <motion.div
              id="example-preview"
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.35, delay: 0.08, ease: EDITORIAL_EASE }}
              className="lg:col-span-6 flex"
            >
              <div className="w-full editorial-grid-bg rounded-xl border border-[#DEDCD3] dark:border-[var(--rc-border)] p-4 sm:p-6 flex flex-col justify-between">
                <div className="rounded-lg bg-[#FFFEFA] border border-[#DEDCD3] shadow-[0_1px_2px_rgba(32,37,34,0.04)] dark:bg-[var(--rc-surface)] dark:border-[var(--rc-border-strong)] dark:shadow-[var(--rc-shadow-elevated)] overflow-hidden">
                  <div className="px-4 sm:px-5 py-3 border-b border-[#DEDCD3] bg-[#F5F2EA]/65 dark:border-[var(--rc-border)] dark:bg-[var(--rc-surface-band)] flex flex-wrap items-center justify-between gap-2">
                    <span className="font-mono text-[11px] text-[#777970] dark:text-[var(--rc-ink-secondary)]">
                      {activeSample.reportCode} · {activeSample.date}
                    </span>

                    <div
                      role="tablist"
                      aria-label="Sample investigation previews"
                      className="flex items-center gap-1"
                    >
                      {SAMPLE_REPORTS.map((sample) => {
                        const active = sample.id === selectedId;
                        return (
                          <button
                            key={sample.id}
                            type="button"
                            role="tab"
                            aria-selected={active}
                            onClick={() => setSelectedId(sample.id)}
                            className={`px-2.5 py-1 rounded text-[11px] font-medium transition-colors whitespace-nowrap cursor-pointer ${
                              active
                                ? 'bg-[#245B49] text-[#FFFEFA] dark:bg-[var(--rc-cta-bg)] dark:text-[var(--rc-cta-ink)]'
                                : 'text-[#777970] hover:text-[#202522] hover:bg-[#EFECE3] dark:text-[var(--rc-ink-secondary)] dark:hover:text-[var(--rc-ink)] dark:hover:bg-[var(--rc-elevated)]'
                            }`}
                          >
                            {sample.tabLabel}
                          </button>
                        );
                      })}
                    </div>
                  </div>

                  <AnimatePresence mode="wait">
                    <motion.div
                      key={activeSample.id}
                      initial={{ opacity: 0, y: 4 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, y: -4 }}
                      transition={{ duration: 0.16, ease: EDITORIAL_EASE }}
                      className="p-5 sm:p-6 space-y-5"
                    >
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div className="space-y-1.5 flex-1 min-w-[200px]">
                          <p className="font-mono text-[11px] text-[#777970] dark:text-[var(--rc-ink-secondary)]">
                            Claim under review · {activeSample.category}
                          </p>
                          <h2 className="font-serif text-[22px] sm:text-[24px] font-medium text-[#202522] dark:text-[var(--rc-ink)] leading-snug">
                            &ldquo;{activeSample.claim}&rdquo;
                          </h2>
                        </div>
                        <AssessmentBadge assessment={activeSample.assessment} />
                      </div>

                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5 pt-4 border-t border-[#DEDCD3] dark:border-[var(--rc-border)]">
                        <div className="rounded-md border border-[#C6D9CB] bg-[#DCE9DF]/60 dark:border-[var(--rc-support-border)] dark:bg-[var(--rc-support-tint)] p-3.5 space-y-2">
                          <div className="flex items-center justify-between gap-2">
                            <span className="inline-flex items-center gap-1.5 font-mono text-[11px] font-medium text-[#1D4A3B] dark:text-[var(--rc-support-ink)]">
                              <CheckCircle2 className="w-3.5 h-3.5" aria-hidden="true" />
                              Supporting
                            </span>
                            <span className="font-mono text-[10px] text-[#4C6457] dark:text-[var(--rc-support-meta)]">
                              {activeSample.supporting.date}
                            </span>
                          </div>
                          <p className="text-[12px] font-semibold text-[#202522] dark:text-[var(--rc-ink)]">
                            {activeSample.supporting.publisher}
                          </p>
                          <p className="text-[12.5px] text-[#202522]/85 dark:text-[var(--rc-ink-prose)] leading-relaxed">
                            {activeSample.supporting.excerpt}
                          </p>
                        </div>

                        <div className="rounded-md border border-[#DFC3BD] bg-[#F1DEDA]/65 dark:border-[var(--rc-contradict-border)] dark:bg-[var(--rc-contradict-tint)] p-3.5 space-y-2">
                          <div className="flex items-center justify-between gap-2">
                            <span className="inline-flex items-center gap-1.5 font-mono text-[11px] font-medium text-[#6E2924] dark:text-[var(--rc-contradict-ink)]">
                              <XCircle className="w-3.5 h-3.5" aria-hidden="true" />
                              Contradicting
                            </span>
                            <span className="font-mono text-[10px] text-[#7D4B46] dark:text-[var(--rc-contradict-meta)]">
                              {activeSample.contradicting.date}
                            </span>
                          </div>
                          <p className="text-[12px] font-semibold text-[#202522] dark:text-[var(--rc-ink)]">
                            {activeSample.contradicting.publisher}
                          </p>
                          <p className="text-[12.5px] text-[#202522]/85 dark:text-[var(--rc-ink-prose)] leading-relaxed">
                            {activeSample.contradicting.excerpt}
                          </p>
                        </div>
                      </div>

                      <div className="rounded-md border border-[#DFCFA3] bg-[#F2E8CE]/60 px-3.5 py-2.5 flex items-start gap-2.5 text-[12.5px] text-[#4D3D1A] leading-relaxed">
                        <Scale className="w-4 h-4 shrink-0 mt-0.5 text-[#5C491F] dark:text-[var(--rc-context-ink)]" aria-hidden="true" />
                        <div>
                          <span className="font-mono text-[11px] font-medium dark:text-[var(--rc-context-ink)] mr-1.5">
                            Contextual note:
                          </span>
                          <span>{activeSample.contextualNote}</span>
                        </div>
                      </div>
                    </motion.div>
                  </AnimatePresence>
                </div>

                <div className="mt-3 px-1 flex items-center justify-between text-[11px] font-mono text-[#777970] dark:text-[var(--rc-ink-secondary)]">
                  <span>Sample format preview</span>
                  <span>Live reports cite retrieved URLs verbatim</span>
                </div>
              </div>
            </motion.div>
          </div>
        </section>

        <section className="border-y border-[#DEDCD3] bg-[#FFFEFA] dark:border-[var(--rc-border)] dark:bg-[var(--rc-surface-band)]">
          <div className="max-w-6xl mx-auto px-5 sm:px-8 py-12 sm:py-16 grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
            <div className="lg:col-span-7">
              <p className="font-serif text-3xl sm:text-4xl lg:text-[44px] font-normal tracking-[-0.02em] text-[#202522] dark:text-[var(--rc-ink)] leading-tight">
                Evidence first. Conclusions second.
              </p>
            </div>
            <div className="lg:col-span-5">
              <p className="text-[15px] text-[#777970] dark:text-[var(--rc-ink-secondary)] leading-relaxed">
                Most tools hand you a confident paragraph with hidden assumptions.
                RealityCheck puts the retrieved passages, publisher origins, and
                unanswered gaps on the table first.
              </p>
            </div>
          </div>
        </section>

        <section id="how-it-works" className="max-w-6xl mx-auto px-5 sm:px-8 py-20 lg:py-24">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-start">
            <div className="lg:col-span-5 lg:sticky lg:top-24 space-y-4">
              <p className="font-mono text-[11px] tracking-[0.06em] text-[#245B49] dark:text-[var(--rc-accent)]">
                How it works
              </p>
              <h2 className="font-serif text-3xl sm:text-4xl font-normal tracking-[-0.02em] text-[#202522] dark:text-[var(--rc-ink)] leading-[1.15] text-balance">
                A transparent pipeline from raw claim to cited dossier
              </h2>
              <p className="text-[15px] text-[#777970] dark:text-[var(--rc-ink-secondary)] leading-relaxed">
                Every report follows a structured four-part editorial workflow designed to
                preserve source traceability and prevent fabricated citations.
              </p>

              <div className="pt-4">
                <div className="rounded-lg border border-[#DEDCD3] bg-[#FFFEFA] dark:border-[var(--rc-border)] dark:bg-[var(--rc-surface)] dark:shadow-[var(--rc-shadow-card)] p-4 space-y-2.5">
                  <div className="flex items-center justify-between text-[11px] font-mono text-[#777970] dark:text-[var(--rc-ink-secondary)]">
                    <span>Citation integrity check</span>
                    <span className="text-[#245B49] dark:text-[var(--rc-accent)] font-medium">Strict URL match</span>
                  </div>
                  <p className="text-[13px] text-[#202522] dark:text-[var(--rc-ink-prose)] leading-relaxed">
                    Any source URL returned during analysis must match a URL retrieved in
                    the live search step—unverified links are rejected before saving.
                  </p>
                </div>
              </div>
            </div>

            <div className="lg:col-span-7 border-t border-[#DEDCD3] dark:border-[var(--rc-border)]">
              {PROCESS_STEPS.map((step) => (
                <div
                  key={step.number}
                  className="py-7 border-b border-[#DEDCD3] dark:border-[var(--rc-border)] grid grid-cols-1 sm:grid-cols-12 gap-3 sm:gap-6 items-baseline"
                >
                  <div className="sm:col-span-2">
                    <span className="font-mono text-[13px] text-[#245B49] dark:text-[var(--rc-accent)] tabular-nums font-medium">
                      {step.number}
                    </span>
                  </div>
                  <div className="sm:col-span-10 space-y-2">
                    <h3 className="font-serif text-2xl font-normal text-[#202522] dark:text-[var(--rc-ink)]">
                      {step.title}
                    </h3>
                    <p className="text-[15px] text-[#777970] dark:text-[var(--rc-ink-secondary)] leading-relaxed">
                      {step.body}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section id="about" className="border-t border-[#DEDCD3] bg-[#FFFEFA] dark:border-[var(--rc-border)] dark:bg-[var(--rc-surface-band)] py-20 lg:py-24">
          <div className="max-w-6xl mx-auto px-5 sm:px-8 space-y-12">
            <div className="max-w-2xl space-y-3">
              <p className="font-mono text-[11px] tracking-[0.06em] text-[#245B49] dark:text-[var(--rc-accent)]">
                Editorial architecture
              </p>
              <h2 className="font-serif text-3xl sm:text-4xl font-normal tracking-[-0.02em] text-[#202522] dark:text-[var(--rc-ink)] leading-[1.15] text-balance">
                Designed for reading complex evidence without visual noise
              </h2>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-stretch">
              <article className="lg:col-span-7 rounded-lg border border-[#DEDCD3] bg-[#F5F2EA]/55 dark:border-[var(--rc-border)] dark:bg-[var(--rc-surface)] dark:shadow-[var(--rc-shadow-card)] p-7 sm:p-8 flex flex-col justify-between gap-6">
                <div className="space-y-3">
                  <span className="font-mono text-[11px] text-[#777970] dark:text-[var(--rc-ink-secondary)]">
                    01 · Discover relevant sources
                  </span>
                  <h3 className="font-serif text-2xl sm:text-[28px] font-normal text-[#202522] dark:text-[var(--rc-ink)] leading-snug">
                    Live search retrieval with automatic URL deduplication
                  </h3>
                  <p className="text-[15px] text-[#777970] dark:text-[var(--rc-ink-secondary)] leading-relaxed max-w-xl">
                    Before any summary is written, RealityCheck retrieves live web sources,
                    strips tracking parameters, removes duplicate mirrors, and preserves the
                    original publisher domain and publication date.
                  </p>
                </div>

                <div className="rounded-md border border-[#DEDCD3] bg-[#FFFEFA] divide-y divide-[#DEDCD3] dark:border-[var(--rc-border)] dark:bg-[var(--rc-recessed)] dark:divide-[var(--rc-border)] font-mono text-[12px]">
                  <div className="px-4 py-2.5 flex items-center justify-between gap-3">
                    <span className="text-[#202522] dark:text-[var(--rc-ink)] truncate">example.org/report?utm_source=...</span>
                    <span className="text-[#245B49] dark:text-[var(--rc-support-ink)] shrink-0">Canonical kept</span>
                  </div>
                  <div className="px-4 py-2.5 flex items-center justify-between gap-3">
                    <span className="text-[#777970] dark:text-[var(--rc-ink-secondary)] truncate">www.example.org/report/</span>
                    <span className="text-[#777970] dark:text-[var(--rc-ink-secondary)] shrink-0">Duplicate skipped</span>
                  </div>
                </div>
              </article>

              <article className="lg:col-span-5 rounded-lg border border-[#DEDCD3] bg-[#FFFEFA] dark:border-[var(--rc-border)] dark:bg-[var(--rc-surface)] dark:shadow-[var(--rc-shadow-card)] p-7 sm:p-8 flex flex-col justify-between gap-6">
                <div className="space-y-3">
                  <span className="font-mono text-[11px] text-[#777970] dark:text-[var(--rc-ink-secondary)]">
                    02 · Compare different perspectives
                  </span>
                  <h3 className="font-serif text-2xl font-normal text-[#202522] dark:text-[var(--rc-ink)] leading-snug">
                    Side-by-side separation instead of one averaged answer
                  </h3>
                  <p className="text-[14.5px] text-[#777970] dark:text-[var(--rc-ink-secondary)] leading-relaxed">
                    Evidence passages are sorted into distinct buckets so supporting
                    findings never erase contradicting observations or crucial context.
                  </p>
                </div>

                <div className="space-y-2 font-mono text-[12px]">
                  <div className="px-3.5 py-2 rounded border border-[#B7D2BF] bg-[#DCE9DF] text-[#1D4A3B] dark:border-[var(--rc-support-border)] dark:bg-[var(--rc-support-bg)] dark:text-[var(--rc-support-ink)]">
                    Supporting evidence · Direct confirmation
                  </div>
                  <div className="px-3.5 py-2 rounded border border-[#DEC0B9] bg-[#F1DEDA] text-[#6E2924] dark:border-[var(--rc-contradict-border)] dark:bg-[var(--rc-contradict-bg)] dark:text-[var(--rc-contradict-ink)]">
                    Contradicting evidence · Counter-findings
                  </div>
                  <div className="px-3.5 py-2 rounded border border-[#DFCFA3] bg-[#F2E8CE] text-[#5C491F] dark:border-[var(--rc-context-border)] dark:bg-[var(--rc-context-bg)] dark:text-[var(--rc-context-ink)]">
                    Contextual evidence · Scope &amp; nuance
                  </div>
                </div>
              </article>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-stretch">
              <article className="lg:col-span-5 rounded-lg border border-[#DEDCD3] bg-[#FFFEFA] dark:border-[var(--rc-border)] dark:bg-[var(--rc-surface)] dark:shadow-[var(--rc-shadow-card)] p-7 sm:p-8 flex flex-col justify-between gap-5">
                <div className="space-y-3">
                  <span className="font-mono text-[11px] text-[#777970] dark:text-[var(--rc-ink-secondary)]">
                    03 · Understand conflicting evidence
                  </span>
                  <h3 className="font-serif text-2xl font-normal text-[#202522] dark:text-[var(--rc-ink)] leading-snug">
                    Honest uncertainty over forced verdicts
                  </h3>
                  <p className="text-[14.5px] text-[#777970] dark:text-[var(--rc-ink-secondary)] leading-relaxed">
                    When retrieved snippets conflict or lack primary data, RealityCheck
                    explicitly labels the record as mixed or insufficient evidence and lists
                    what the investigation cannot establish.
                  </p>
                </div>
                <p className="pt-4 border-t border-[#DEDCD3] dark:border-[var(--rc-border)] font-mono text-[11px] text-[#777970] dark:text-[var(--rc-ink-secondary)]">
                  Assessment reflects retrieved snippets—never absolute truth.
                </p>
              </article>

              <article className="lg:col-span-7 rounded-lg border border-[#DEDCD3] bg-[#F5F2EA]/55 dark:border-[var(--rc-border)] dark:bg-[var(--rc-surface)] dark:shadow-[var(--rc-shadow-card)] p-7 sm:p-8 flex flex-col justify-between gap-6">
                <div className="space-y-3">
                  <span className="font-mono text-[11px] text-[#777970] dark:text-[var(--rc-ink-secondary)]">
                    04 · Review traceable citations
                  </span>
                  <h3 className="font-serif text-2xl sm:text-[28px] font-normal text-[#202522] dark:text-[var(--rc-ink)] leading-snug">
                    Every extracted passage links straight back to its origin
                  </h3>
                  <p className="text-[15px] text-[#777970] dark:text-[var(--rc-ink-secondary)] leading-relaxed max-w-xl">
                    Inspect the quoted excerpt, read why it was classified that way, and
                    open the primary publisher URL in one click inside your private
                    investigation archive.
                  </p>
                </div>

                <div className="flex flex-wrap items-center justify-between gap-3 pt-4 border-t border-[#DEDCD3] dark:border-[var(--rc-border)] text-[13px]">
                  <span className="font-mono text-[12px] text-[#777970] dark:text-[var(--rc-ink-secondary)]">
                    Private archive · Searchable by claim &amp; assessment
                  </span>
                  <span className="inline-flex items-center gap-1.5 font-medium text-[#245B49] dark:text-[var(--rc-accent)]">
                    <span>View original source</span>
                    <ExternalLink className="w-3.5 h-3.5" aria-hidden="true" />
                  </span>
                </div>
              </article>
            </div>
          </div>
        </section>

        <section className="border-t border-[#DEDCD3] bg-[#F5F2EA] dark:border-[var(--rc-border)] dark:bg-[var(--rc-bg)] py-20 lg:py-24">
          <div className="max-w-4xl mx-auto px-5 sm:px-8 text-center space-y-6">
            <p className="font-mono text-[11px] tracking-[0.06em] text-[#245B49] dark:text-[var(--rc-accent)]">
              Ready to examine a source
            </p>
            <h2 className="font-serif text-3xl sm:text-5xl font-normal tracking-[-0.025em] text-[#202522] dark:text-[var(--rc-ink)] leading-[1.1] text-balance">
              Make your next claim worth investigating.
            </h2>
            <p className="text-[16px] text-[#777970] dark:text-[var(--rc-ink-secondary)] max-w-xl mx-auto leading-relaxed">
              Open your research desk to submit a claim, inspect retrieved sources, and
              build a structured dossier you can revisit anytime.
            </p>
            <div className="pt-2 flex flex-wrap items-center justify-center gap-3.5">
              <motion.div whileTap={{ scale: 0.985 }}>
                <Link
                  to={primaryDestination}
                  className="inline-flex items-center gap-2 px-6 py-3 text-[14px] font-semibold rounded-md bg-[#245B49] hover:bg-[#1B4739] text-[#FFFEFA] dark:bg-[var(--rc-cta-bg)] dark:hover:bg-[var(--rc-cta-hover)] dark:text-[var(--rc-cta-ink)] dark:shadow-[var(--rc-shadow-cta)] transition-colors"
                >
                  <span>Start an investigation</span>
                  <ArrowRight className="w-4 h-4" aria-hidden="true" />
                </Link>
              </motion.div>
              {!isAuthenticated ? (
                <Link
                  to="/login"
                  className="inline-flex items-center px-5 py-3 text-[14px] font-medium rounded-md border border-[#DEDCD3] bg-[#FFFEFA] hover:bg-[#EFECE3] text-[#202522] dark:border-[var(--rc-border)] dark:bg-[var(--rc-elevated)] dark:hover:bg-[var(--rc-elevated-hover)] dark:hover:border-[var(--rc-border-strong)] dark:text-[var(--rc-ink)] transition-colors"
                >
                  Login to existing desk
                </Link>
              ) : null}
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-[#DEDCD3] bg-[#FFFEFA] dark:border-[var(--rc-border)] dark:bg-[var(--rc-surface-band)] py-10">
        <div className="max-w-6xl mx-auto px-5 sm:px-8 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-6">
          <div className="space-y-1.5">
            <BrandMark to="/" />
            <p className="text-[12.5px] text-[#777970] dark:text-[var(--rc-ink-secondary)]">
              Don&apos;t Just Believe. Investigate. · Evidence assessments reflect retrieved sources.
            </p>
            {FOOTER_AUTHOR_NAME ? (
              <p className="text-[12px] text-[#777970] dark:text-[var(--rc-ink-secondary)]">
                Built by{' '}
                {FOOTER_GITHUB_URL ? (
                  <a
                    href={FOOTER_GITHUB_URL}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="font-medium text-[#202522] dark:text-[var(--rc-ink)] underline decoration-[#DEDCD3] dark:decoration-[var(--rc-border-strong)] underline-offset-4 hover:text-[#245B49] dark:hover:text-[var(--rc-accent)] hover:decoration-[#245B49] dark:hover:decoration-[var(--rc-accent)] transition-colors"
                  >
                    {FOOTER_AUTHOR_NAME}
                  </a>
                ) : (
                  <span className="font-medium text-[#202522] dark:text-[var(--rc-ink)]">{FOOTER_AUTHOR_NAME}</span>
                )}{' '}
                &middot; Apache-2.0 Open Source
              </p>
            ) : null}
          </div>

          <div className="flex flex-wrap items-center gap-6 text-[13px] font-medium text-[#777970] dark:text-[var(--rc-ink-secondary)]">
            <a href="#how-it-works" className="hover:text-[#202522] dark:hover:text-[var(--rc-ink)] transition-colors">
              How it works
            </a>
            <a href="#about" className="hover:text-[#202522] dark:hover:text-[var(--rc-ink)] transition-colors">
              About
            </a>
            {FOOTER_GITHUB_URL ? (
              <a
                href={FOOTER_GITHUB_URL}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 hover:text-[#202522] dark:hover:text-[var(--rc-ink)] transition-colors"
              >
                <span>GitHub</span>
                <ExternalLink className="w-3.5 h-3.5" aria-hidden="true" />
              </a>
            ) : null}
            <Link to="/login" className="hover:text-[#202522] dark:hover:text-[var(--rc-ink)] transition-colors">
              Login
            </Link>
            <Link to="/register" className="hover:text-[#245B49] text-[#202522] dark:text-[var(--rc-ink)] dark:hover:text-[var(--rc-accent)] transition-colors">
              Get started
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
