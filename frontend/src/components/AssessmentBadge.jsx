import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  HelpCircle,
  Scale,
  XCircle,
} from 'lucide-react';

const ASSESSMENT_STYLES = {
  'Strongly supported by retrieved evidence': {
    icon: CheckCircle2,
    classes:
      'text-[var(--rc-support-ink)] bg-[var(--rc-support-bg)] border-[var(--rc-support-border)]',
  },
  'Partially supported': {
    icon: CheckCircle2,
    classes:
      'text-[var(--rc-partial-ink)] bg-[var(--rc-partial-bg)] border-[var(--rc-partial-border)]',
  },
  'Mixed evidence': {
    icon: Scale,
    classes:
      'text-[var(--rc-context-ink)] bg-[var(--rc-context-bg)] border-[var(--rc-context-border)]',
  },
  'Not supported by retrieved evidence': {
    icon: XCircle,
    classes:
      'text-[var(--rc-contradict-ink)] bg-[var(--rc-contradict-bg)] border-[var(--rc-contradict-border)]',
  },
  'Insufficient evidence': {
    icon: HelpCircle,
    classes:
      'text-[var(--rc-neutral-ink)] bg-[var(--rc-neutral-bg)] border-[var(--rc-neutral-border)]',
  },
  'Pending analysis': {
    icon: Clock,
    classes:
      'text-[var(--rc-neutral-ink)] bg-[var(--rc-neutral-bg)] border-[var(--rc-neutral-border)]',
  },
};

export default function AssessmentBadge({ assessment, className = '' }) {
  const label = assessment || 'Insufficient evidence';
  const config = ASSESSMENT_STYLES[label] || {
    icon: AlertTriangle,
    classes:
      'text-[var(--rc-neutral-ink)] bg-[var(--rc-neutral-bg)] border-[var(--rc-neutral-border)]',
  };
  const Icon = config.icon;

  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-sm border text-[11px] font-mono font-medium tracking-[0.01em] whitespace-nowrap shrink-0 ${config.classes} ${className}`}
    >
      <Icon className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
      <span>{label}</span>
    </span>
  );
}
