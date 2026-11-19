import { redirect } from "next/navigation"

/** Reports are opened from the sidebar; no separate index page. */
export default function ReportsPage() {
  redirect("/app")
}
