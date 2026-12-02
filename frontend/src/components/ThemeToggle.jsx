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
      className={`inline-flex items-center justify-center w-9 h-9 rounded-md border border-[#DEDCD3] bg-[#FFFEFA] hover:bg-[#EFECE3] text-[#202522] dark:border-[var(--rc-border)] dark:bg-[var(--rc-elevated)] dark:hover:bg-[var(--rc-elevated-hover)] dark:hover:border-[var(--rc-border-strong)] dark:text-[var(--rc-accent)] transition-colors cursor-pointer shrink-0 ${className}`}
    >
      {isDark ? (
        <Sun className="w-4 h-4" aria-hidden="true" />
      ) : (
        <Moon className="w-4 h-4" aria-hidden="true" />
      )}
    </button>
  );
}
