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
    classes: 'text-[#1D4A3B] bg-[#DCE9DF] border-[#B7D2BF]',
  },
  'Partially supported': {
    icon: CheckCircle2,
    classes: 'text-[#245B49] bg-[#E8F0EA] border-[#C5DACB]',
  },
  'Mixed evidence': {
    icon: Scale,
    classes: 'text-[#5C491F] bg-[#F2E8CE] border-[#DFCFA3]',
  },
  'Not supported by retrieved evidence': {
    icon: XCircle,
    classes: 'text-[#6E2924] bg-[#F1DEDA] border-[#DEC0B9]',
  },
  'Insufficient evidence': {
    icon: HelpCircle,
    classes: 'text-[#4D504A] bg-[#EFECE3] border-[#DEDCD3]',
  },
  'Pending analysis': {
    icon: Clock,
    classes: 'text-[#4D504A] bg-[#EFECE3] border-[#DEDCD3]',
  },
};

export default function AssessmentBadge({ assessment, className = '' }) {
  const label = assessment || 'Insufficient evidence';
  const config = ASSESSMENT_STYLES[label] || {
    icon: AlertTriangle,
    classes: 'text-[#4D504A] bg-[#EFECE3] border-[#DEDCD3]',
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
