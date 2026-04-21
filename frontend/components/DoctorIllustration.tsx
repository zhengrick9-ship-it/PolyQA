export default function DoctorIllustration({
  className = '',
}: {
  className?: string;
}) {
  return (
    <div className={`relative aspect-square w-full max-w-[420px] ${className}`.trim()}>
      <svg viewBox="0 0 420 420" className="h-full w-full" aria-hidden="true">
        <defs>
          <linearGradient id="coat" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#ffffff" />
            <stop offset="100%" stopColor="#e8edf3" />
          </linearGradient>
          <linearGradient id="skinLarge" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#ffd9b5" />
            <stop offset="100%" stopColor="#ffc186" />
          </linearGradient>
          <linearGradient id="shirt" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#0ea5b7" />
            <stop offset="100%" stopColor="#0f766e" />
          </linearGradient>
        </defs>

        <circle cx="210" cy="210" r="180" fill="rgba(255,255,255,0.55)" />
        <ellipse cx="210" cy="125" rx="74" ry="84" fill="url(#skinLarge)" />
        <path d="M136 118c0-58 31-90 74-90s74 32 74 90v10H136z" fill="#8a4312" />
        <rect x="123" y="103" width="64" height="42" rx="10" fill="none" stroke="#6b3412" strokeWidth="10" />
        <rect x="233" y="103" width="64" height="42" rx="10" fill="none" stroke="#6b3412" strokeWidth="10" />
        <path d="M187 122h46" stroke="#6b3412" strokeWidth="10" strokeLinecap="round" />
        <path d="M175 182c22-16 48-16 70 0" stroke="#8a4312" strokeWidth="10" strokeLinecap="round" />
        <path d="M178 204h64v30h-64z" fill="#f3a462" opacity="0.9" />

        <path d="M102 336c0-88 43-134 108-134s108 46 108 134v30H102z" fill="url(#coat)" stroke="#94a3b8" strokeWidth="5" />
        <path d="M210 230l-44 111h88z" fill="url(#shirt)" />
        <path d="M126 342l45-47" stroke="#94a3b8" strokeWidth="5" strokeLinecap="round" />
        <path d="M294 342l-45-47" stroke="#94a3b8" strokeWidth="5" strokeLinecap="round" />
        <path d="M156 246l-18 46" stroke="#94a3b8" strokeWidth="5" strokeLinecap="round" />
        <path d="M264 246l18 46" stroke="#94a3b8" strokeWidth="5" strokeLinecap="round" />

        <rect x="267" y="278" width="42" height="34" rx="6" fill="#dc2626" />
        <path d="M276 295h24" stroke="#fff" strokeWidth="5" strokeLinecap="round" />
        <path d="M288 284v22" stroke="#fff" strokeWidth="5" strokeLinecap="round" />
      </svg>
    </div>
  );
}
