import { LlmKeysSettings } from "@/features/settings/components/llm-keys-settings"

export default function SettingsPage() {
  return (
    <div className="h-full overflow-y-auto">
      <div className="mx-auto w-full max-w-2xl px-4 py-8 sm:px-6">
        <LlmKeysSettings />
      </div>
    </div>
  )
}
