import { Link } from 'react-router-dom';

function BrandSymbol({ className = 'w-5 h-5' }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden="true"
      className={className}
    >
      <path
        d="M5 3.75H13.5L17.25 7.5V19.25C17.25 19.8023 16.8023 20.25 16.25 20.25H5C4.44772 20.25 4 19.8023 4 19.25V4.75C4 4.19772 4.44772 3.75 5 3.75Z"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinejoin="round"
      />
      <path
        d="M13.25 3.75V7.75H17.25"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinejoin="round"
      />
      <path
        d="M7.25 9.75H12"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
      />
      <circle
        cx="13.5"
        cy="14.5"
        r="3.25"
        style={{ fill: 'var(--rc-bg)', stroke: 'var(--rc-accent)' }}
        strokeWidth="1.75"
      />
      <path
        d="M16 17L19.25 20.25"
        style={{ stroke: 'var(--rc-accent)' }}
        strokeWidth="1.75"
        strokeLinecap="round"
      />
    </svg>
  );
}

export default function BrandMark({ to = '/', onClick, className = '' }) {
  return (
    <Link
      to={to}
      onClick={onClick}
      className={`inline-flex items-center gap-2.5 text-[var(--rc-ink)] hover:opacity-85 transition-opacity whitespace-nowrap shrink-0 ${className}`}
    >
      <BrandSymbol className="w-5 h-5 text-[var(--rc-ink)] shrink-0" />
      <span className="font-serif text-[21px] font-medium tracking-[-0.02em] leading-none">
        RealityCheck
      </span>
    </Link>
  );
}
