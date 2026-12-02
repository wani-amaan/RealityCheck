import { AlertCircle, X } from 'lucide-react';

export default function ErrorMessage({
  title = 'Something went wrong',
  message,
  onDismiss,
}) {
  if (!message) {
    return null;
  }

  return (
    <div
      role="alert"
      className="rounded-md border border-[var(--rc-contradict-alert-border)] bg-[var(--rc-contradict-alert-bg)] text-[var(--rc-contradict-text)] px-4 py-3 text-[13px] flex items-start justify-between gap-3"
    >
      <div className="flex items-start gap-2.5">
        <AlertCircle
          className="w-4 h-4 text-[var(--rc-contradict-icon)] shrink-0 mt-0.5"
          aria-hidden="true"
        />
        <div>
          <p className="font-semibold text-[var(--rc-contradict-title)]">{title}</p>
          <p className="mt-0.5 text-[var(--rc-contradict-text)] leading-relaxed">{message}</p>
        </div>
      </div>

      {onDismiss ? (
        <button
          type="button"
          onClick={onDismiss}
          aria-label="Dismiss error"
          className="text-[var(--rc-contradict-meta)] hover:text-[var(--rc-contradict-title)] p-1 rounded-md transition-colors cursor-pointer shrink-0"
        >
          <X className="w-4 h-4" />
        </button>
      ) : null}
    </div>
  );
}
