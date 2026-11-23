import { useId } from 'react';

export function BrandMark({ size = 38 }: { size?: number }) {
  const gradientId = `brand-gradient-${useId().replace(/:/g, '')}`;
  return (
    <svg
      aria-hidden="true"
      focusable="false"
      height={size}
      viewBox="0 0 40 40"
      width={size}
    >
      <defs>
        <linearGradient gradientUnits="userSpaceOnUse" id={gradientId} x1="4" x2="36" y1="2" y2="38">
          <stop stopColor="#FF9A6F" />
          <stop offset="1" stopColor="#FF5A36" />
        </linearGradient>
      </defs>
      <rect fill={`url(#${gradientId})`} height="40" rx="13" width="40" />
      <path
        d="M20 8.6l8.6 3.3v6.6c0 5.2-3.5 9.2-8.6 10.9-5.1-1.7-8.6-5.7-8.6-10.9v-6.6L20 8.6z"
        fill="#FFF7F2"
        fillOpacity="0.96"
      />
      <path
        d="M16.1 19.9l2.8 2.8 5.2-5.6"
        fill="none"
        stroke="#FF5A36"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth="2.6"
      />
      <circle cx="31" cy="9.6" fill="#FFF1E8" r="3" />
    </svg>
  );
}

export function Brand({ subtitle = '家庭保障规划' }: { subtitle?: string }) {
  return (
    <>
      <span className="brand__mark">
        <BrandMark />
      </span>
      <span className="brand__text">
        <strong>
          智能保险顾问<span className="brand__tag">Agent</span>
        </strong>
        <small>{subtitle}</small>
      </span>
    </>
  );
}
