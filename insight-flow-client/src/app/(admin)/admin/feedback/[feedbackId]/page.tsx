import { AdminFeedbackDetailPage } from "@/features/admin/components/admin-feedback-detail-page"

type AdminFeedbackDetailRouteProps = {
  params: Promise<{ feedbackId: string }>
}

export default async function AdminFeedbackDetailRoute({
  params,
}: AdminFeedbackDetailRouteProps) {
  const { feedbackId } = await params
  return <AdminFeedbackDetailPage feedbackId={feedbackId} />
}
