import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AnimatePresence, motion } from 'motion/react';
import { ArrowRight, ExternalLink, Globe, Search } from 'lucide-react';
import AppShell from '../components/AppShell.jsx';
import ErrorMessage from '../components/ErrorMessage.jsx';
import InvestigationProgressTimeline from '../components/InvestigationProgressTimeline.jsx';
import LoadingSpinner from '../components/LoadingSpinner.jsx';
import { PageTransition } from '../components/MotionPrimitives.jsx';
import {
  createInvestigation,
  extractApiError,
  previewSearchSources,
} from '../services/api.js';
import { formatSourceTier, getSafeHttpUrl } from '../utils/formatters.js';

const MAX_CLAIM_LENGTH = 5000;
const MIN_CLAIM_LENGTH = 10;

const CATEGORIES = [
  '',
  'Science & Health',
  'Politics & Policy',
  'Economics & Business',
  'Technology & AI',
  'Climate & Energy',
  'Society & Culture',
  'Other',
];

const CATEGORY_SOURCE_HINTS = {
  'Science & Health':
    'Prioritizes WHO, NIH/PubMed, CDC, FDA, ICMR, Cochrane, Nature, Lancet & NEJM alongside open web search.',
  'Politics & Policy':
    'Prioritizes official legislatures, courts, statutes, election commissions, UN/EU records & non-partisan policy institutes alongside open web search.',
  'Economics & Business':
    'Prioritizes central banks (Fed, RBI, ECB, BoE), IMF, World Bank, OECD, WTO & official statistics agencies alongside open web search.',
  'Technology & AI':
    'Prioritizes NIST, CISA, MeitY, IEEE, ACM, top university labs, arXiv & OECD tech briefs alongside open web search.',
  'Climate & Energy':
    'Prioritizes IPCC, IEA, NOAA, NASA, EPA, EIA, Ember, Our World in Data & peer-reviewed journals alongside open web search.',
  'Society & Culture':
    'Prioritizes UNESCO, UNICEF, ILO, OHCHR, national censuses, national archives & reputable reference outlets alongside open web search.',
  Other:
    'Automatically detects subject keywords from your claim and searches across open web and authoritative reference sources.',
  '':
    'Optional: auto-detects subject keywords from your claim and queries open web + matching trusted sources.',
};

const EXAMPLE_CLAIMS = [
  'Does remote work improve employee productivity?',
  'Are electric vehicles better for the environment?',
  "Does social media affect students' academic performance?",
];

export default function InvestigatePage() {
  const navigate = useNavigate();

  const [claim, setClaim] = useState('');
  const [category, setCategory] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [searching, setSearching] = useState(false);
  const [searchResult, setSearchResult] = useState(null);
  const [error, setError] = useState('');

  const isMountedRef = useRef(true);
  const abortControllerRef = useRef(null);

  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
      abortControllerRef.current?.abort();
    };
  }, []);

  const trimmedLength = claim.trim().length;
  const remaining = MAX_CLAIM_LENGTH - claim.length;

  const validateClaim = () => {
    const cleaned = claim.trim();
    if (cleaned.length < MIN_CLAIM_LENGTH) {
      setError(`Please enter a factual claim of at least ${MIN_CLAIM_LENGTH} characters.`);
      return null;
    }
    if (cleaned.length > MAX_CLAIM_LENGTH) {
      setError(`Claim must not exceed ${MAX_CLAIM_LENGTH} characters.`);
      return null;
    }
    return cleaned;
  };

  const handlePreviewSearch = async () => {
    if (submitting || searching) return;
    setError('');
    const cleaned = validateClaim();
    if (!cleaned) {
      return;
    }

    abortControllerRef.current?.abort();
    const controller = new AbortController();
    abortControllerRef.current = controller;

    setSearching(true);
    setSearchResult(null);
    try {
      const data = await previewSearchSources({
        query: cleaned,
        category: category || null,
        signal: controller.signal,
      });
      if (isMountedRef.current) {
        setSearchResult(data);
      }
    } catch (err) {
      if (err?.code === 'ERR_CANCELED' || !isMountedRef.current) {
        return;
      }
      setError(extractApiError(err, 'Unable to retrieve external search sources.'));
    } finally {
      if (isMountedRef.current) {
        setSearching(false);
      }
    }
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (submitting || searching) return;
    setError('');
    const cleaned = validateClaim();
    if (!cleaned) {
      return;
    }

    abortControllerRef.current?.abort();
    const controller = new AbortController();
    abortControllerRef.current = controller;

    setSubmitting(true);
    try {
      const created = await createInvestigation({
        claim: cleaned,
        category: category || null,
        signal: controller.signal,
      });
      if (!isMountedRef.current) {
        return;
      }
      if (!created || !Number.isInteger(Number(created.id))) {
        throw new Error(
          'Unexpected response from the server when creating this investigation.'
        );
      }
      navigate(`/investigations/${created.id}`);
    } catch (err) {
      if (err?.code === 'ERR_CANCELED' || !isMountedRef.current) {
        return;
      }
      setError(extractApiError(err, 'Unable to submit claim for investigation.'));
    } finally {
      if (isMountedRef.current) {
        setSubmitting(false);
      }
    }
  };

  const handleSelectExample = (example) => {
    if (submitting || searching) return;
    setError('');
    setClaim(example);
  };

  const handleTextareaKeyDown = (event) => {
    if ((event.metaKey || event.ctrlKey) && event.key === 'Enter') {
      event.preventDefault();
      handleSubmit(event);
    }
  };

  const busy = submitting || searching;

  return (
    <AppShell
      title="New investigation"
      breadcrumb="RealityCheck"
      showNewAction={false}
    >
      <PageTransition className="max-w-3xl mx-auto space-y-8">
        <div className="pb-6 border-b border-[var(--rc-border)] space-y-2">
          <p className="font-mono text-[11px] text-[var(--rc-accent)]">
            Submit a factual claim
          </p>
          <h1 className="font-serif text-[36px] sm:text-[44px] font-normal tracking-[-0.02em] text-[var(--rc-ink)] leading-[1.1] text-balance">
            What are we investigating today?
          </h1>
          <p className="text-[15.5px] text-[var(--rc-ink-secondary)] leading-relaxed max-w-2xl">
            Enter a factual claim. RealityCheck will search for relevant information and
            examine the available evidence.
          </p>
        </div>

        {error ? (
          <ErrorMessage
            title="Investigation error"
            message={error}
            onDismiss={() => setError('')}
          />
        ) : null}

        <AnimatePresence mode="wait">
          {submitting ? (
            <InvestigationProgressTimeline key="progress-timeline" claim={claim.trim()} />
          ) : (
            <motion.div
              key="investigate-form"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.18 }}
              className="space-y-8"
            >
              <form
                onSubmit={handleSubmit}
                noValidate
                className="rounded-lg bg-[var(--rc-surface)] border border-[var(--rc-border)] shadow-[var(--rc-shadow-card)] p-6 sm:p-8 space-y-6"
              >
                <div>
                  <div className="flex items-center justify-between gap-4 mb-2.5">
                    <label
                      htmlFor="claim-textarea"
                      className="text-[13px] font-semibold text-[var(--rc-ink)]"
                    >
                      Claim or statement to investigate
                    </label>
                    <div className="flex items-center gap-3">
                      {claim.length > 0 && !busy ? (
                        <button
                          type="button"
                          onClick={() => {
                            setClaim('');
                            setError('');
                          }}
                          className="text-[12px] font-medium text-[var(--rc-ink-secondary)] hover:text-[var(--rc-ink)] transition-colors cursor-pointer"
                        >
                          Clear
                        </button>
                      ) : null}
                      <span
                        className={`text-[12px] font-mono tabular-nums ${
                          remaining < 100
                            ? 'text-[var(--rc-contradict-icon)] dark:text-[var(--rc-contradict-ink)] font-medium'
                            : 'text-[var(--rc-ink-secondary)]'
                        }`}
                      >
                        {claim.length.toLocaleString()} / {MAX_CLAIM_LENGTH.toLocaleString()}
                      </span>
                    </div>
                  </div>

                  <textarea
                    id="claim-textarea"
                    rows={6}
                    maxLength={MAX_CLAIM_LENGTH}
                    value={claim}
                    onChange={(e) => setClaim(e.target.value)}
                    onKeyDown={handleTextareaKeyDown}
                    disabled={busy}
                    placeholder="Example: Global solar electricity generation surpassed 1,500 terawatt-hours in 2023."
                    className="w-full rounded-md bg-[var(--rc-input-bg)] border border-[var(--rc-border)] focus:border-[var(--rc-accent)] px-4 py-3.5 text-[15px] text-[var(--rc-ink)] placeholder:text-[var(--rc-placeholder)] focus:outline-none transition-colors leading-relaxed resize-y"
                  />
                  <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-[12px] font-mono text-[var(--rc-ink-secondary)]">
                    <p>
                      Minimum {MIN_CLAIM_LENGTH} characters · Current trimmed length:{' '}
                      <span className="tabular-nums text-[var(--rc-ink)]">{trimmedLength}</span>
                    </p>
                    <span>Ctrl / ⌘ + Enter to investigate</span>
                  </div>
                  <p className="mt-1.5 text-[12px] text-[var(--rc-ink-secondary)] leading-relaxed">
                    Submitted claims are sent to external search and AI providers for source retrieval and analysis, and reports stay private to your account until deleted.
                  </p>
                </div>

                <div className="space-y-2">
                  <div className="max-w-xs">
                    <label
                      htmlFor="claim-category"
                      className="block text-[13px] font-medium text-[var(--rc-ink)] mb-2"
                    >
                      Topic / domain{' '}
                      <span className="text-[var(--rc-ink-secondary)] font-normal">(optional)</span>
                    </label>
                    <select
                      id="claim-category"
                      value={category}
                      onChange={(e) => setCategory(e.target.value)}
                      disabled={busy}
                      className="w-full rounded-md bg-[var(--rc-input-bg)] border border-[var(--rc-border)] focus:border-[var(--rc-accent)] px-3.5 py-2.5 text-[13.5px] text-[var(--rc-ink)] focus:outline-none transition-colors"
                    >
                      {CATEGORIES.map((cat) => (
                        <option
                          key={cat || 'none'}
                          value={cat}
                          style={{ backgroundColor: 'var(--rc-surface)', color: 'var(--rc-ink)' }}
                        >
                          {cat || 'Auto-detect from claim (optional)'}
                        </option>
                      ))}
                    </select>
                  </div>
                  <p className="text-[12px] text-[var(--rc-ink-secondary)] leading-relaxed">
                    {CATEGORY_SOURCE_HINTS[category] || CATEGORY_SOURCE_HINTS['']}
                  </p>
                </div>

                <div className="pt-5 border-t border-[var(--rc-border)] flex flex-wrap items-center justify-between gap-3">
                  <motion.button
                    type="button"
                    whileTap={{ scale: 0.985 }}
                    onClick={handlePreviewSearch}
                    disabled={busy}
                    className="inline-flex items-center gap-2 px-4 py-2.5 text-[13px] font-medium rounded-md border border-[var(--rc-border)] bg-[var(--rc-btn-soft-bg)] hover:bg-[var(--rc-btn-soft-hover)] hover:border-[var(--rc-border-strong)] disabled:opacity-60 disabled:cursor-not-allowed text-[var(--rc-ink)] transition-colors whitespace-nowrap shrink-0 cursor-pointer"
                  >
                    {searching ? (
                      <LoadingSpinner label="Searching sources..." size="sm" />
                    ) : (
                      <>
                        <Globe className="w-4 h-4 text-[var(--rc-accent)]" aria-hidden="true" />
                        <span>Preview search sources</span>
                      </>
                    )}
                  </motion.button>

                  <motion.button
                    type="submit"
                    whileTap={{ scale: 0.985 }}
                    disabled={busy}
                    className="inline-flex items-center gap-2 px-6 py-2.5 text-[13.5px] font-semibold rounded-md bg-[var(--rc-cta-bg)] hover:bg-[var(--rc-cta-hover)] disabled:opacity-60 disabled:cursor-not-allowed text-[var(--rc-cta-ink)] shadow-[var(--rc-shadow-cta)] transition-colors whitespace-nowrap shrink-0 cursor-pointer"
                  >
                    <Search className="w-4 h-4" aria-hidden="true" />
                    <span>Run investigation</span>
                  </motion.button>
                </div>
              </form>

              <section className="space-y-3">
                <p className="font-mono text-[11px] text-[var(--rc-ink-secondary)]">
                  Example claims to try (click to populate)
                </p>
                <div className="divide-y divide-[var(--rc-border)] rounded-lg border border-[var(--rc-border)] bg-[var(--rc-surface)] shadow-[var(--rc-shadow-card)] overflow-hidden">
                  {EXAMPLE_CLAIMS.map((example) => (
                    <button
                      key={example}
                      type="button"
                      onClick={() => handleSelectExample(example)}
                      className="w-full px-4 py-3 text-left text-[14px] bg-transparent text-[var(--rc-ink)] hover:bg-[var(--rc-row-hover)] transition-colors flex items-center justify-between gap-3 cursor-pointer"
                    >
                      <span className="font-serif text-[17px] leading-snug">
                        &ldquo;{example}&rdquo;
                      </span>
                      <ArrowRight
                        className="w-3.5 h-3.5 text-[var(--rc-ink-secondary)] shrink-0"
                        aria-hidden="true"
                      />
                    </button>
                  ))}
                </div>
              </section>
            </motion.div>
          )}
        </AnimatePresence>

        {!submitting && searchResult ? (
          <section className="rounded-lg bg-[var(--rc-surface)] border border-[var(--rc-border)] shadow-[var(--rc-shadow-card)] p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-[var(--rc-border)]">
              <h2 className="font-serif text-xl font-normal text-[var(--rc-ink)]">
                Retrieved search sources
              </h2>
              <div className="flex items-center gap-2 text-[11px] font-mono tabular-nums text-[var(--rc-ink-secondary)]">
                <span>Provider: {searchResult.provider}</span>
                <span aria-hidden="true">·</span>
                <span>{searchResult.total_results} deduplicated results</span>
              </div>
            </div>

            {searchResult.results?.length === 0 ? (
              <p className="text-[14px] text-[var(--rc-ink-secondary)]">
                No valid results were returned by the search provider for this query.
              </p>
            ) : (
              <>
                <div className="divide-y divide-[var(--rc-border)]">
                  {searchResult.results.map((item) => (
                    <article key={item.url} className="py-4 first:pt-0 last:pb-0 space-y-1.5">
                      <div className="flex items-start justify-between gap-3">
                        <h3 className="font-serif text-[18px] font-medium text-[var(--rc-ink)] leading-snug">
                          {item.title}
                        </h3>
                        {getSafeHttpUrl(item.url) ? (
                          <a
                            href={getSafeHttpUrl(item.url)}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 text-[12px] font-medium text-[var(--rc-accent)] hover:text-[var(--rc-accent-hover)] whitespace-nowrap shrink-0"
                          >
                            <span>Source</span>
                            <ExternalLink className="w-3 h-3" aria-hidden="true" />
                          </a>
                        ) : null}
                      </div>

                      <div className="flex flex-wrap items-center gap-2 text-[11px] font-mono text-[var(--rc-ink-secondary)]">
                        <span className="text-[var(--rc-ink)] font-medium">{item.publisher}</span>
                        {item.published_at ? (
                          <>
                            <span aria-hidden="true">·</span>
                            <span className="tabular-nums">{item.published_at}</span>
                          </>
                        ) : null}
                        {formatSourceTier(item.source_tier) ? (
                          <>
                            <span aria-hidden="true">·</span>
                            <span
                              className={
                                item.source_tier === 'low_confidence'
                                  ? 'text-[var(--rc-contradict-ink)]'
                                  : 'text-[var(--rc-accent)]'
                              }
                            >
                              {formatSourceTier(item.source_tier)}
                            </span>
                          </>
                        ) : null}
                      </div>

                      <p className="text-[13.5px] text-[var(--rc-ink-secondary)] leading-relaxed">
                        {item.snippet}
                      </p>
                    </article>
                  ))}
                </div>

                <div className="pt-4 border-t border-[var(--rc-border)] flex justify-end">
                  <button
                    type="button"
                    disabled={busy}
                    onClick={handleSubmit}
                    className="inline-flex items-center gap-2 px-5 py-2.5 text-[13px] font-semibold rounded-md bg-[var(--rc-cta-bg)] hover:bg-[var(--rc-cta-hover)] disabled:opacity-60 text-[var(--rc-cta-ink)] shadow-[var(--rc-shadow-cta)] transition-colors whitespace-nowrap cursor-pointer"
                  >
                    <Search className="w-4 h-4" aria-hidden="true" />
                    <span>Run full investigation</span>
                  </button>
                </div>
              </>
            )}
          </section>
        ) : null}
      </PageTransition>
    </AppShell>
  );
}
