/** Decorative SVG charts for the marketing hero (CSS-animated). */
export function HeroCharts() {
  return (
    <div
      className="marketing-hero-charts relative mx-auto w-full max-w-xl"
      aria-hidden
    >
      <svg
        viewBox="0 0 480 280"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="h-auto w-full"
      >
        <defs>
          <linearGradient id="heroAreaFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="var(--primary)" stopOpacity="0.28" />
            <stop offset="100%" stopColor="var(--primary)" stopOpacity="0" />
          </linearGradient>
          <linearGradient id="heroLineStroke" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor="var(--primary)" stopOpacity="0.55" />
            <stop offset="100%" stopColor="var(--primary)" />
          </linearGradient>
        </defs>

        <g stroke="currentColor" className="text-border" strokeWidth="1">
          <line x1="48" y1="40" x2="48" y2="220" />
          <line x1="48" y1="220" x2="440" y2="220" />
          <line
            x1="48"
            y1="100"
            x2="440"
            y2="100"
            strokeDasharray="4 6"
            opacity="0.5"
          />
          <line
            x1="48"
            y1="160"
            x2="440"
            y2="160"
            strokeDasharray="4 6"
            opacity="0.5"
          />
        </g>

        <g className="text-primary">
          <rect
            className="marketing-bar marketing-bar-1"
            x="72"
            y="100"
            width="36"
            height="120"
            rx="4"
            fill="currentColor"
            opacity="0.35"
          />
          <rect
            className="marketing-bar marketing-bar-2"
            x="128"
            y="60"
            width="36"
            height="160"
            rx="4"
            fill="currentColor"
            opacity="0.5"
          />
          <rect
            className="marketing-bar marketing-bar-3"
            x="184"
            y="130"
            width="36"
            height="90"
            rx="4"
            fill="currentColor"
            opacity="0.4"
          />
          <rect
            className="marketing-bar marketing-bar-4"
            x="240"
            y="80"
            width="36"
            height="140"
            rx="4"
            fill="currentColor"
            opacity="0.55"
          />
        </g>

        <path
          className="marketing-area"
          d="M72 168 L128 118 L184 148 L240 96 L296 128 L352 78 L408 108 L408 220 L72 220 Z"
          fill="url(#heroAreaFill)"
        />
        <path
          className="marketing-line"
          d="M72 168 L128 118 L184 148 L240 96 L296 128 L352 78 L408 108"
          stroke="url(#heroLineStroke)"
          strokeWidth="3"
          strokeLinecap="round"
          strokeLinejoin="round"
          fill="none"
        />
        <g className="text-primary">
          <circle
            className="marketing-dot marketing-dot-1"
            cx="128"
            cy="118"
            r="4.5"
            fill="currentColor"
          />
          <circle
            className="marketing-dot marketing-dot-2"
            cx="240"
            cy="96"
            r="4.5"
            fill="currentColor"
          />
          <circle
            className="marketing-dot marketing-dot-3"
            cx="352"
            cy="78"
            r="4.5"
            fill="currentColor"
          />
        </g>
      </svg>
    </div>
  )
}
