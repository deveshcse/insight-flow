import { ReportShell } from "@/features/reports/components/report-shell"

type ReportPageProps = {
  params: Promise<{ reportId: string }>
}

export default async function ReportPage({ params }: ReportPageProps) {
  const { reportId } = await params
  return <ReportShell reportId={reportId} />
}
