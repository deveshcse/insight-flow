import { LoaderCircleIcon } from "lucide-react"

import { cn } from "@/lib/utils"

type ReportLoadingProps = {
  label?: string
  className?: string
  size?: "sm" | "md"
}

export function ReportLoading({
  label = "Loading…",
  className,
  size = "md",
}: ReportLoadingProps) {
  const iconClass = size === "sm" ? "size-3.5" : "size-5"
  return (
    <div
      className={cn(
        "flex items-center justify-center gap-2 text-muted-foreground",
        size === "sm" ? "text-xs" : "py-10 text-sm",
        className
      )}
      role="status"
      aria-live="polite"
    >
      <LoaderCircleIcon className={cn(iconClass, "animate-spin")} />
      <span>{label}</span>
    </div>
  )
}
