/** Login brand-panel illustration: directors around the board table, the chair (red) at the head. */
export function BoardroomArt({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 600 440" className={className} role="img" aria-label="Directors seated around a boardroom table, the chair at the head">
      <defs>
        <filter id="ba-sh" x="-30%" y="-30%" width="160%" height="170%">
          <feDropShadow dx="0" dy="10" stdDeviation="12" floodColor="#000" floodOpacity=".55" />
        </filter>
        <linearGradient id="ba-dk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#f2f2f2" /><stop offset="1" stopColor="#c9c9c9" /></linearGradient>
        <linearGradient id="ba-gy" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#8f8f8f" /><stop offset="1" stopColor="#6a6a6a" /></linearGradient>
        <linearGradient id="ba-rd" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#e2344f" /><stop offset="1" stopColor="#b8162f" /></linearGradient>
        <linearGradient id="ba-top" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#262626" /><stop offset="1" stopColor="#1b1b1b" /></linearGradient>
      </defs>

      {/* floor */}
      <ellipse cx="300" cy="372" rx="250" ry="34" fill="#1c1c1c" />
      <ellipse cx="300" cy="370" rx="190" ry="22" fill="#232323" />

      {/* back directors */}
      <path d="M168 262c0-34 18-54 46-54s46 20 46 54z" fill="url(#ba-gy)" />
      <circle cx="214" cy="180" r="22" fill="url(#ba-gy)" />
      <path d="M340 262c0-34 18-54 46-54s46 20 46 54z" fill="url(#ba-gy)" />
      <circle cx="386" cy="180" r="22" fill="url(#ba-gy)" />

      {/* chair, head of table */}
      <path d="M244 236c0-40 22-62 56-62s56 22 56 62z" fill="url(#ba-rd)" />
      <path d="M288 176l12 14 12-14z" fill="#fff" />
      <path d="M296 190h8l3 24-7 8-7-8z" fill="#141414" />
      <circle cx="300" cy="138" r="26" fill="url(#ba-rd)" />

      {/* table */}
      <path d="M214 232 H386 L470 344 H130 Z" fill="url(#ba-top)" stroke="#D11F3E" strokeWidth="14" strokeLinejoin="round" filter="url(#ba-sh)" />
      <path d="M137 352 H463" stroke="#b8162f" strokeWidth="5" strokeLinecap="round" opacity=".5" />

      {/* papers on the table */}
      <rect x="276" y="246" width="48" height="30" rx="4" fill="#2c2c2c" stroke="#3d3d3d" />
      <rect x="283" y="254" width="22" height="3" rx="1.5" fill="#D11F3E" />
      <rect x="283" y="261" width="32" height="3" rx="1.5" fill="#5a5a5a" />
      <rect x="283" y="267" width="26" height="3" rx="1.5" fill="#5a5a5a" />
      <g transform="rotate(-8 217 307)">
        <rect x="190" y="290" width="54" height="34" rx="5" fill="#2c2c2c" stroke="#3d3d3d" />
        <rect x="198" y="300" width="28" height="3" rx="1.5" fill="#5a5a5a" />
        <rect x="198" y="307" width="36" height="3" rx="1.5" fill="#5a5a5a" />
      </g>
      <g transform="rotate(8 383 307)">
        <rect x="356" y="290" width="54" height="34" rx="5" fill="#2c2c2c" stroke="#3d3d3d" />
        <rect x="364" y="300" width="28" height="3" rx="1.5" fill="#5a5a5a" />
        <rect x="364" y="307" width="36" height="3" rx="1.5" fill="#5a5a5a" />
      </g>
      <circle cx="300" cy="314" r="9" fill="#D11F3E" />
      <path d="M296 314l3 3 5-6" stroke="#fff" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round" />

      {/* front directors */}
      <path d="M60 372c0-50 26-80 66-80s66 30 66 80z" fill="url(#ba-dk)" />
      <circle cx="126" cy="250" r="31" fill="url(#ba-dk)" />
      <path d="M408 372c0-50 26-80 66-80s66 30 66 80z" fill="url(#ba-dk)" />
      <circle cx="474" cy="250" r="31" fill="url(#ba-dk)" />

      {/* accents */}
      <g fill="#D11F3E">
        <circle cx="230" cy="70" r="3.5" />
        <circle cx="400" cy="100" r="2.5" opacity=".7" />
        <circle cx="560" cy="250" r="2.5" />
      </g>
      <path d="M60 180v12M54 186h12" stroke="#444" strokeWidth="1.6" />
    </svg>
  );
}


/** Outline of the Acentria "A" mark, used as a faint backdrop on the login panel. */
export function BrandMarkOutline({ className }: { className?: string }) {
  return (
    <svg viewBox="30 30 236 284" fill="none" stroke="#D11F3E" strokeWidth=".6" className={className} aria-hidden="true">
      <polygon points="222.71 132.66 177.24 132.66 148.33 77.64 171.03 34.43 171.06 34.43 222.71 132.66" />
      <polygon points="125.53 34.43 81.29 118.58 55.6 167.4 34.43 207.65 79.93 207.65 101.1 167.4 108.91 152.56 171.03 34.43 125.53 34.43" />
      <polygon points="262.38 210.7 257.38 220.22 239.65 253.94 234.65 263.43 210.23 309.86 186.69 268.18 211.91 220.22 216.91 210.7 218.5 207.68 234.65 176.98 239.65 167.49 260.79 207.68 262.38 210.7" />
      <polygon points="239.65 167.49 234.65 176.98 218.5 207.68 152.5 207.68 129.76 167.43 239.62 167.43 239.65 167.49" />
    </svg>
  );
}
