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
            className="fixed inset-0 bg-[#202522]/40 dark:bg-[var(--rc-backdrop)] backdrop-blur-[2px]"
            aria-hidden="true"
          />

          <motion.div
            initial={{ opacity: 0, scale: 0.97, y: 6 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.97, y: 6 }}
            transition={{ duration: 0.18, ease: EDITORIAL_EASE }}
            className="relative z-10 w-full max-w-md rounded-lg bg-[#FFFEFA] border border-[#DEDCD3] dark:bg-[var(--rc-surface)] dark:border-[var(--rc-border-strong)] dark:shadow-[var(--rc-shadow-modal)] p-6 shadow-lg"
          >
            <div className="flex items-start justify-between gap-4">
              <div>
                <h2
                  id="confirm-dialog-title"
                  className="font-serif text-xl font-medium text-[#202522] dark:text-[var(--rc-ink)]"
                >
                  {title}
                </h2>
                {description ? (
                  <p className="mt-2 text-[14px] text-[#777970] dark:text-[var(--rc-ink-secondary)] leading-relaxed">
                    {description}
                  </p>
                ) : null}
              </div>

              <button
                type="button"
                disabled={loading}
                onClick={onCancel}
                aria-label="Close dialog"
                className="p-1.5 rounded-md text-[#777970] hover:text-[#202522] hover:bg-[#F5F2EA] dark:text-[var(--rc-ink-secondary)] dark:hover:text-[var(--rc-ink)] dark:hover:bg-[var(--rc-elevated)] transition-colors cursor-pointer disabled:opacity-50"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="mt-6 pt-4 border-t border-[#DEDCD3] dark:border-[var(--rc-border)] flex flex-wrap items-center justify-end gap-2.5">
              <button
                type="button"
                disabled={loading}
                onClick={onCancel}
                className="px-4 py-2 text-[13px] font-medium rounded-md border border-[#DEDCD3] bg-[#FFFEFA] hover:bg-[#F5F2EA] text-[#202522] dark:border-[var(--rc-border)] dark:bg-[var(--rc-elevated)] dark:hover:bg-[var(--rc-elevated-hover)] dark:text-[var(--rc-ink)] transition-colors cursor-pointer disabled:opacity-50"
              >
                {cancelLabel}
              </button>
              <button
                type="button"
                disabled={loading}
                onClick={onConfirm}
                className={`px-4 py-2 text-[13px] font-semibold rounded-md transition-colors cursor-pointer disabled:opacity-60 ${
                  confirmTone === 'danger'
                    ? 'bg-[#8F352E] hover:bg-[#762923] text-[#FFFEFA] dark:bg-[var(--rc-danger-btn-bg)] dark:hover:bg-[var(--rc-danger-btn-hover)] dark:text-[var(--rc-danger-btn-ink)]'
                    : 'bg-[#245B49] hover:bg-[#1B4739] text-[#FFFEFA] dark:bg-[var(--rc-cta-bg)] dark:hover:bg-[var(--rc-cta-hover)] dark:text-[var(--rc-cta-ink)]'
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
