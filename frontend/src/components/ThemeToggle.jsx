import { Moon, Sun } from 'lucide-react';
import { useTheme } from '../context/ThemeContext.jsx';

export default function ThemeToggle({ className = '' }) {
  const { isDark, toggleTheme } = useTheme();
  const nextLabel = isDark ? 'Switch to light mode' : 'Switch to dark mode';

  return (
    <button
      type="button"
      aria-label={nextLabel}
      aria-pressed={isDark}
      title={nextLabel}
      data-no-print="true"
      onClick={toggleTheme}
      className={`inline-flex items-center justify-center w-9 h-9 rounded-md border border-[var(--rc-border)] bg-[var(--rc-btn-sec-bg)] hover:bg-[var(--rc-btn-sec-hover)] hover:border-[var(--rc-border-strong)] text-[var(--rc-ink)] dark:text-[var(--rc-accent)] transition-colors cursor-pointer shrink-0 ${className}`}
    >
      {isDark ? (
        <Sun className="w-4 h-4" aria-hidden="true" />
      ) : (
        <Moon className="w-4 h-4" aria-hidden="true" />
      )}
    </button>
  );
}
