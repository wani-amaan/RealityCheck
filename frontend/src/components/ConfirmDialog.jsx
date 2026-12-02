import { useEffect } from 'react';
import { AnimatePresence, motion } from 'motion/react';
import { X } from 'lucide-react';
import { EDITORIAL_EASE } from './MotionPrimitives.jsx';

export default function ConfirmDialog({
  open,
  title = 'Confirm action',
  description,
  confirmLabel = 'Confirm',
  cancelLabel = 'Cancel',
  confirmTone = 'danger',
  loading = false,
  onConfirm,
  onCancel,
}) {
  useEffect(() => {
    if (!open) return undefined;
    const handleKeyDown = (event) => {
      if (event.key === 'Escape' && !loading) {
        onCancel?.();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [open, loading, onCancel]);

  return (
    <AnimatePresence>
      {open ? (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center p-4"
          role="dialog"
          aria-modal="true"
          aria-labelledby="confirm-dialog-title"
        >
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.16 }}
            onClick={() => {
              if (!loading) onCancel?.();
            }}
            className="fixed inset-0 bg-[var(--rc-backdrop)] backdrop-blur-[2px]"
            aria-hidden="true"
          />

          <motion.div
            initial={{ opacity: 0, scale: 0.97, y: 6 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.97, y: 6 }}
            transition={{ duration: 0.18, ease: EDITORIAL_EASE }}
            className="relative z-10 w-full max-w-md rounded-lg bg-[var(--rc-surface)] border border-[var(--rc-border)] dark:border-[var(--rc-border-strong)] shadow-[var(--rc-shadow-modal)] p-6"
          >
            <div className="flex items-start justify-between gap-4">
              <div>
                <h2
                  id="confirm-dialog-title"
                  className="font-serif text-xl font-medium text-[var(--rc-ink)]"
                >
                  {title}
                </h2>
                {description ? (
                  <p className="mt-2 text-[14px] text-[var(--rc-ink-secondary)] leading-relaxed">
                    {description}
                  </p>
                ) : null}
              </div>

              <button
                type="button"
                disabled={loading}
                onClick={onCancel}
                aria-label="Close dialog"
                className="p-1.5 rounded-md text-[var(--rc-ink-secondary)] hover:text-[var(--rc-ink)] hover:bg-[var(--rc-row-hover)] transition-colors cursor-pointer disabled:opacity-50"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="mt-6 pt-4 border-t border-[var(--rc-border)] flex flex-wrap items-center justify-end gap-2.5">
              <button
                type="button"
                disabled={loading}
                onClick={onCancel}
                className="px-4 py-2 text-[13px] font-medium rounded-md border border-[var(--rc-border)] bg-[var(--rc-btn-sec-bg)] hover:bg-[var(--rc-btn-sec-hover)] text-[var(--rc-ink)] transition-colors cursor-pointer disabled:opacity-50"
              >
                {cancelLabel}
              </button>
              <button
                type="button"
                disabled={loading}
                onClick={onConfirm}
                className={`px-4 py-2 text-[13px] font-semibold rounded-md transition-colors cursor-pointer disabled:opacity-60 ${
                  confirmTone === 'danger'
                    ? 'bg-[var(--rc-danger-btn-bg)] hover:bg-[var(--rc-danger-btn-hover)] text-[var(--rc-danger-btn-ink)]'
                    : 'bg-[var(--rc-cta-bg)] hover:bg-[var(--rc-cta-hover)] text-[var(--rc-cta-ink)]'
                }`}
              >
                {loading ? 'Deleting...' : confirmLabel}
              </button>
            </div>
          </motion.div>
        </div>
      ) : null}
    </AnimatePresence>
  );
}
