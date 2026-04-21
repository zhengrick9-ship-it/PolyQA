interface BrandMarkProps {
  compact?: boolean;
  subtitle?: string;
  className?: string;
}

function DoctorBadge() {
  return (
    <svg viewBox="0 0 96 96" className="h-11 w-11" aria-hidden="true">
      <defs>
        <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#fff7ed" />
          <stop offset="100%" stopColor="#eff6ff" />
        </linearGradient>
        <linearGradient id="skin" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#ffd8b0" />
          <stop offset="100%" stopColor="#ffc48a" />
        </linearGradient>
      </defs>

      <rect x="4" y="4" width="88" height="88" rx="28" fill="url(#bg)" />
      <ellipse cx="48" cy="31" rx="20" ry="21" fill="url(#skin)" />
      <path d="M28 31c0-15 9-22 20-22s20 7 20 22v3H28z" fill="#8a4312" />
      <rect x="23" y="28" width="18" height="12" rx="4" fill="none" stroke="#6b3412" strokeWidth="4" />
      <rect x="55" y="28" width="18" height="12" rx="4" fill="none" stroke="#6b3412" strokeWidth="4" />
      <path d="M41 34h14" stroke="#6b3412" strokeWidth="4" strokeLinecap="round" />
      <path d="M38 48c6-4 14-4 20 0" stroke="#8a4312" strokeWidth="4" strokeLinecap="round" />
      <path d="M32 55h32l12 21H20z" fill="#f8fafc" stroke="#94a3b8" strokeWidth="3" strokeLinejoin="round" />
      <path d="M48 57l-8 17h16z" fill="#0f766e" />
      <rect x="60" y="60" width="12" height="9" rx="2" fill="#dc2626" />
      <path d="M62 64h8" stroke="#fff" strokeWidth="2" strokeLinecap="round" />
      <path d="M66 61v6" stroke="#fff" strokeWidth="2" strokeLinecap="round" />
    </svg>
  );
}

export default function BrandMark({
  compact = false,
  subtitle = '文档问答工作台',
  className = '',
}: BrandMarkProps) {
  return (
    <div className={`flex items-center gap-3 ${className}`.trim()}>
      <div className="flex h-14 w-14 items-center justify-center rounded-[18px] border border-slate-900/10 bg-[linear-gradient(135deg,#fff7ed,#f8fafc)] shadow-[0_10px_24px_rgba(15,23,42,0.10)]">
        <DoctorBadge />
      </div>
      {!compact && (
        <div className="min-w-0">
          <div className="text-[11px] uppercase tracking-[0.26em] text-slate-400">Baoli Smart Guide</div>
          <div className="mt-1 text-xl font-semibold tracking-tight text-slate-900">保利智能导诊</div>
          <div className="text-sm text-slate-500">{subtitle}</div>
        </div>
      )}
    </div>
  );
}
