import { cn } from "@/lib/utils"
import { siteConfig } from "@/config/site"

type SiteLogoProps = {
  className?: string
  markClassName?: string
  showWordmark?: boolean
}

/** SVG mark + optional InsightFlow wordmark for marketing and app chrome. */
export function SiteLogo({
  className,
  markClassName,
  showWordmark = true,
}: SiteLogoProps) {
  return (
    <span className={cn("inline-flex items-center gap-2.5", className)}>
      <svg
        viewBox="0 0 32 32"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden
        className={cn("size-8 shrink-0", markClassName)}
      >
        <rect
          width="32"
          height="32"
          rx="8"
          className="fill-primary"
        />
        <path
          d="M7 21V17.5M11.5 21V14M16 21V11M20.5 21V15.5"
          stroke="currentColor"
          className="text-primary-foreground"
          strokeWidth="2"
          strokeLinecap="round"
        />
        <path
          d="M7 12.5C10 12.5 11 9 14.5 9C18 9 19 13 22.5 11.5C24.5 10.6 25.5 9 25.5 9"
          stroke="currentColor"
          className="text-primary-foreground"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          fill="none"
        />
      </svg>
      {showWordmark ? (
        <span className="text-base font-semibold tracking-tight text-foreground">
          {siteConfig.name}
        </span>
      ) : (
        <span className="sr-only">{siteConfig.name}</span>
      )}
    </span>
  )
}
