import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Trash2 } from 'lucide-react';
import AssessmentBadge from './AssessmentBadge.jsx';
import ConfirmDialog from './ConfirmDialog.jsx';
import { formatDate } from '../utils/formatters.js';

export default function InvestigationCard({
  investigation,
  onDelete,
  deleting = false,
}) {
  const [confirmOpen, setConfirmOpen] = useState(false);

  const handleConfirmDelete = async () => {
    await onDelete?.(investigation.id);
    setConfirmOpen(false);
  };

  return (
    <>
      <article className="py-5 border-b border-[#DEDCD3] dark:border-[var(--rc-border)] last:border-b-0 flex flex-col gap-3">
        <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
          <div className="min-w-0 flex-1 space-y-1.5">
            <div className="flex flex-wrap items-center gap-2 text-[11px] font-mono text-[#777970] dark:text-[var(--rc-ink-secondary)] tabular-nums">
              <span>{investigation.category || 'General'}</span>
              <span aria-hidden="true">·</span>
              <span>{formatDate(investigation.created_at)}</span>
              <span aria-hidden="true">·</span>
              <span>
                {investigation.evidence_count ?? 0}{' '}
                {(investigation.evidence_count ?? 0) === 1 ? 'source' : 'sources'}
              </span>
            </div>

            <Link
              to={`/investigations/${investigation.id}`}
              className="font-serif text-[19px] font-medium text-[#202522] hover:text-[#245B49] dark:text-[var(--rc-ink)] dark:hover:text-[var(--rc-accent)] transition-colors leading-snug block"
            >
              {investigation.original_claim}
            </Link>
          </div>

          <AssessmentBadge assessment={investigation.assessment} />
        </div>

        {investigation.summary ? (
          <p className="text-[14px] text-[#777970] dark:text-[var(--rc-ink-secondary)] leading-relaxed line-clamp-2 max-w-3xl">
            {investigation.summary}
          </p>
        ) : null}

        <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
          <Link
            to={`/investigations/${investigation.id}`}
            className="inline-flex items-center gap-1.5 text-[13px] font-medium text-[#245B49] hover:text-[#1B4739] dark:text-[var(--rc-accent)] dark:hover:text-[var(--rc-accent-hover)] transition-colors whitespace-nowrap"
          >
            <span>View report</span>
            <ArrowRight className="w-3.5 h-3.5" aria-hidden="true" />
          </Link>

          {onDelete ? (
            <button
              type="button"
              disabled={deleting}
              onClick={() => setConfirmOpen(true)}
              className="inline-flex items-center gap-1.5 text-[12px] font-medium text-[#777970] hover:text-[#8F352E] dark:text-[var(--rc-ink-secondary)] dark:hover:text-[var(--rc-contradict-ink)] transition-colors cursor-pointer disabled:opacity-50"
            >
              <Trash2 className="w-3.5 h-3.5" aria-hidden="true" />
              <span>Delete</span>
            </button>
          ) : null}
        </div>
      </article>

      <ConfirmDialog
        open={confirmOpen}
        title="Delete investigation report"
        description="This permanently removes the investigation and its retrieved evidence records from your archive."
        confirmLabel="Delete report"
        loading={deleting}
        onConfirm={handleConfirmDelete}
        onCancel={() => setConfirmOpen(false)}
      />
    </>
  );
}
