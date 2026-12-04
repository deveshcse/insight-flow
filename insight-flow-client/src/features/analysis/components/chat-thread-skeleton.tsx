import { Skeleton } from "@/components/ui/skeleton"

/** Scoped loading placeholder for conversation messages only. */
export function ChatThreadSkeleton() {
  return (
    <div
      className="h-full overflow-hidden"
      role="status"
      aria-label="Loading conversation"
    >
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-6 px-4 py-6">
        <div className="flex justify-end">
          <Skeleton className="h-10 w-56 rounded-2xl" />
        </div>

        <div className="flex items-start gap-3">
          <Skeleton className="size-7 shrink-0 rounded-full" />
          <div className="flex flex-1 flex-col gap-2.5 pt-0.5">
            <Skeleton className="h-4 w-3/4" />
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-4 w-5/6" />
          </div>
        </div>

        <div className="flex justify-end">
          <Skeleton className="h-10 w-44 rounded-2xl" />
        </div>

        <div className="flex items-start gap-3">
          <Skeleton className="size-7 shrink-0 rounded-full" />
          <div className="flex flex-1 flex-col gap-2.5 pt-0.5">
            <Skeleton className="h-4 w-2/3" />
            <Skeleton className="h-4 w-11/12" />
          </div>
        </div>
      </div>
    </div>
  )
}
