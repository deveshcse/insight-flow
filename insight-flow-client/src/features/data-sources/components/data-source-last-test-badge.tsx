import { Badge } from "@/components/ui/badge"

type DataSourceLastTestBadgeProps = {
  lastTestedAt: string | null
  lastTestOk: boolean | null
}

export function DataSourceLastTestBadge({
  lastTestedAt,
  lastTestOk,
}: DataSourceLastTestBadgeProps) {
  if (!lastTestedAt) {
    return <Badge variant="outline">Not tested</Badge>
  }
  return (
    <Badge variant={lastTestOk ? "secondary" : "destructive"}>
      {lastTestOk ? "OK" : "Failed"}
    </Badge>
  )
}
