import { Loader2 } from 'lucide-react';

export default function LoadingSpinner({ label = 'Loading...', size = 'md' }) {
  const sizeClass =
    size === 'sm' ? 'w-3.5 h-3.5' : size === 'lg' ? 'w-6 h-6' : 'w-4 h-4';

  return (
    <div
      role="status"
      aria-live="polite"
      className="inline-flex items-center gap-2 text-[13px] text-[#777970] dark:text-[var(--rc-ink-secondary)]"
    >
      <Loader2 className={`${sizeClass} animate-spin text-[#245B49] dark:text-[var(--rc-accent)]`} aria-hidden="true" />
      <span>{label}</span>
    </div>
  );
}
