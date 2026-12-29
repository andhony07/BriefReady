import React from 'react';

interface LogoProps {
  variant?: 'light' | 'dark';
  compact?: boolean;
}

export const Logo: React.FC<LogoProps> = ({ variant = 'dark', compact = false }) => {
  const isLightText = variant === 'light';

  return (
    <div className="inline-flex items-center gap-2.5 select-none">
      <div className="relative flex h-9 w-9 items-center justify-center rounded-xl gradient-accent shadow-glow shrink-0">
        <svg
          width="20"
          height="20"
          viewBox="0 0 24 24"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          aria-hidden="true"
        >
          <path
            d="M6 4.5C6 3.67157 6.67157 3 7.5 3H14.2L19 7.8V19.5C19 20.3284 18.3284 21 17.5 21H7.5C6.67157 21 6 20.3284 6 19.5V4.5Z"
            stroke="white"
            strokeWidth="1.9"
            strokeLinejoin="round"
          />
          <path
            d="M14 3V8H19"
            stroke="white"
            strokeWidth="1.9"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <path
            d="M9.5 14.5L11.5 16.5L15.5 12"
            stroke="#48D6AE"
            strokeWidth="2.2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </div>
      {!compact && (
        <div className="flex flex-col leading-tight">
          <span
            className={`text-[17px] font-bold tracking-tight ${
              isLightText ? 'text-white' : 'text-[#10152B] dark:text-white'
            }`}
          >
            Brief<span className={isLightText ? 'text-[#A78BFA]' : 'text-[#6557F5] dark:text-[#A78BFA]'}>Ready</span>
          </span>
          <span
            className={`text-[10px] font-medium tracking-wide uppercase ${
              isLightText ? 'text-slate-400' : 'text-[#747B91] dark:text-slate-400'
            }`}
          >
            Version 2.0
          </span>
        </div>
      )}
    </div>
  );
};
