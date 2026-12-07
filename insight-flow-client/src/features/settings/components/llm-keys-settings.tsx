"use client"

import { Skeleton } from "@/components/ui/skeleton"
import { Button } from "@/components/ui/button"
import { ReplayTourCard } from "@/features/product-tour/replay-tour-card"
import { LlmProviderKeyCard } from "@/features/settings/components/llm-provider-key-card"
import { useLlmCredentialsList } from "@/features/settings/hooks/use-llm-credentials"
import { useDashboardHeader } from "@/features/dashboard/hooks/use-dashboard-header"

function SettingsLoading() {
  return (
    <div className="space-y-3">
      {Array.from({ length: 4 }).map((_, index) => (
        <Skeleton key={index} className="h-14 w-full rounded-xl" />
      ))}
    </div>
  )
}

export function LlmKeysSettings() {
  const query = useLlmCredentialsList()
  const providers = query.data?.providers || []
  const yourKeys = providers.filter((item) => item.configured)
  const serverDefaults = providers.filter(
    (item) => item.server_configured && !item.configured
  )
  const needsKey = providers.filter(
    (item) => !item.configured && !item.server_configured
  )

  const firstNeedsKey = needsKey[0]?.provider

  useDashboardHeader({ title: "LLM API keys" })

  return (
    <div className="h-full min-h-0 overflow-y-auto">
      <div className="mx-auto w-full max-w-2xl space-y-8 px-4 py-6 sm:px-6">
        <ReplayTourCard />

        <p className="text-muted-foreground text-sm leading-relaxed">
          Add keys only for providers that are not already available from the
          server. Saved keys are encrypted and override server defaults for your
          account.
        </p>

        {query.isLoading ? <SettingsLoading /> : null}

        {query.isError ? (
          <div className="border-destructive/30 bg-destructive/5 space-y-3 rounded-xl border p-4">
            <p className="text-destructive text-sm">
              Could not load LLM credentials.
            </p>
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={() => void query.refetch()}
            >
              Try again
            </Button>
          </div>
        ) : null}

        {!query.isLoading && !query.isError ? (
          <>
            {yourKeys.length || needsKey.length ? (
              <section className="space-y-3">
                <h2 className="text-sm font-medium">Your keys</h2>
                <div className="space-y-3">
                  {[...yourKeys, ...needsKey].map((credential) => (
                    <LlmProviderKeyCard
                      key={credential.provider}
                      credential={credential}
                      defaultOpen={credential.provider === firstNeedsKey}
                    />
                  ))}
                </div>
              </section>
            ) : null}

            {serverDefaults.length ? (
              <section className="space-y-3">
                <div className="space-y-1">
                  <h2 className="text-sm font-medium">Server defaults</h2>
                  <p className="text-muted-foreground text-xs">
                    Ready to use — no personal API key required.
                  </p>
                </div>
                <div className="space-y-3">
                  {serverDefaults.map((credential) => (
                    <LlmProviderKeyCard
                      key={credential.provider}
                      credential={credential}
                    />
                  ))}
                </div>
              </section>
            ) : null}

            {!yourKeys.length && !needsKey.length && !serverDefaults.length ? (
              <p className="text-muted-foreground text-sm">
                No LLM providers are available yet.
              </p>
            ) : null}
          </>
        ) : null}
      </div>
    </div>
  )
}
