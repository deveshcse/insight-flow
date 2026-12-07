"use client"

import { createContext, useContext, type ReactNode } from "react"

type ShareSessionValue = {
  shareToken: string
}

const ShareSessionContext = createContext<ShareSessionValue | null>(null)

export function ShareSessionProvider({
  shareToken,
  children,
}: {
  shareToken: string
  children: ReactNode
}) {
  return (
    <ShareSessionContext.Provider value={{ shareToken }}>
      {children}
    </ShareSessionContext.Provider>
  )
}

/** Present only under `/share/c/:token`. */
export function useShareSession(): ShareSessionValue | null {
  return useContext(ShareSessionContext)
}
