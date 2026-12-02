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
      className="rounded-md border border-[#D8B4AD] bg-[#F1DEDA]/65 px-4 py-3 text-[13px] text-[#59211C] flex items-start justify-between gap-3"
    >
      <div className="flex items-start gap-2.5">
        <AlertCircle
          className="w-4 h-4 text-[#8F352E] dark:text-[var(--rc-contradict-ink)] shrink-0 mt-0.5"
          aria-hidden="true"
        />
        <div>
          <p className="font-semibold text-[#3F1612] dark:text-[var(--rc-ink)]">{title}</p>
          <p className="mt-0.5 text-[#59211C] dark:text-[var(--rc-contradict-ink)] leading-relaxed">{message}</p>
        </div>
      </div>

      {onDismiss ? (
        <button
          type="button"
          onClick={onDismiss}
          aria-label="Dismiss error"
          className="text-[#7E3933] hover:text-[#3F1612] dark:text-[var(--rc-ink-secondary)] dark:hover:text-[var(--rc-ink)] p-1 rounded-md transition-colors cursor-pointer shrink-0"
        >
          <X className="w-4 h-4" />
        </button>
      ) : null}
    </div>
  );
}
