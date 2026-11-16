import { ChatShell } from "@/features/analysis/components/chat-shell"

type ConversationPageProps = {
  params: Promise<{ conversationId: string }>
}

export default async function ConversationPage({
  params,
}: ConversationPageProps) {
  const { conversationId } = await params
  return <ChatShell conversationId={conversationId} title="Conversation" />
}
