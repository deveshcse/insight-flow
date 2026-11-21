"use client"

import Link from "next/link"
import { ArrowLeftIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Separator } from "@/components/ui/separator"
import { SidebarTrigger } from "@/components/ui/sidebar"
import { Skeleton } from "@/components/ui/skeleton"
import { LlmProviderKeyCard } from "@/features/settings/components/llm-provider-key-card"
import { useLlmCredentialsList } from "@/features/settings/hooks/use-llm-credentials"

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
  const yourKeys = providers.filter((item) => item.configured).length
  const serverDefaults = providers.filter(
    (item) => item.server_configured && !item.configured
  ).length

  const firstUnsetIndex = providers.findIndex(
    (item) => !item.configured && !item.server_configured
  )

  return (
    <div className="flex h-full min-h-0 flex-col">
      <header className="bg-background/80 sticky top-0 z-10 border-b backdrop-blur-sm">
        <div className="mx-auto flex w-full max-w-2xl items-center gap-2 px-4 py-3 sm:px-6">
          <SidebarTrigger className="-ms-1" />
          <Separator orientation="vertical" className="mr-1 h-4" />
          <div className="min-w-0 flex-1">
            <h1 className="truncate text-sm font-semibold tracking-tight">
              Settings
            </h1>
            <p className="text-muted-foreground truncate text-xs">
              LLM API keys
            </p>
          </div>
          <Button type="button" variant="ghost" size="sm" asChild>
            <Link href="/app">
              <ArrowLeftIcon />
              Back to chat
            </Link>
          </Button>
        </div>
      </header>

      <div className="flex-1 overflow-y-auto">
        <div className="mx-auto w-full max-w-2xl space-y-6 px-4 py-6 sm:px-6">
          <div className="space-y-2">
            <p className="text-muted-foreground text-sm leading-relaxed">
              Optional bring-your-own keys. Providers with a server default
              already work from env. Your saved keys override those defaults and
              are encrypted at rest.
            </p>
            {!query.isLoading && !query.isError ? (
              <p className="text-muted-foreground text-xs">
                {yourKeys > 0
                  ? `${yourKeys} of your keys saved`
                  : "No personal keys saved yet"}
                {serverDefaults > 0
                  ? ` · ${serverDefaults} server default${serverDefaults === 1 ? "" : "s"} available`
                  : ""}
                .
              </p>
            ) : null}
          </div>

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
            <div className="space-y-3">
              {providers.map((credential, index) => (
                <LlmProviderKeyCard
                  key={credential.provider}
                  credential={credential}
                  defaultOpen={
                    yourKeys === 0 &&
                    serverDefaults === 0 &&
                    index === Math.max(firstUnsetIndex, 0)
                  }
                />
              ))}
            </div>
          ) : null}
        </div>
      </div>
    </div>
  )
}
