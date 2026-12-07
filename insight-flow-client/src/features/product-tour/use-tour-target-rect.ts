"use client"

import { useCallback, useRef, useSyncExternalStore } from "react"

export type TourTargetRect = {
  top: number
  left: number
  width: number
  height: number
}

const PAD = 8

function readTargetRect(targetId: string | undefined): TourTargetRect | null {
  if (!targetId || typeof document === "undefined") return null
  const el = document.querySelector<HTMLElement>(`[data-tour="${targetId}"]`)
  if (!el) return null
  const rect = el.getBoundingClientRect()
  if (rect.width < 1 || rect.height < 1) return null
  return {
    top: rect.top - PAD,
    left: rect.left - PAD,
    width: rect.width + PAD * 2,
    height: rect.height + PAD * 2,
  }
}

function rectCacheKey(targetId: string | undefined, rect: TourTargetRect | null) {
  if (!rect) return `${targetId ?? ""}:null`
  return `${targetId ?? ""}:${rect.top}:${rect.left}:${rect.width}:${rect.height}`
}

/** Tracks the spotlight target’s viewport box; null when missing or disabled. */
export function useTourTargetRect(targetId: string | undefined, enabled: boolean) {
  const cacheRef = useRef<{ key: string; rect: TourTargetRect | null }>({
    key: "",
    rect: null,
  })

  const subscribe = useCallback(
    (onStoreChange: () => void) => {
      if (!enabled) return () => {}

      const notify = () => onStoreChange()
      window.addEventListener("resize", notify)
      window.addEventListener("scroll", notify, true)
      const intervalId = window.setInterval(notify, 400)
      const frameId = window.requestAnimationFrame(notify)

      return () => {
        window.removeEventListener("resize", notify)
        window.removeEventListener("scroll", notify, true)
        window.clearInterval(intervalId)
        window.cancelAnimationFrame(frameId)
      }
    },
    [enabled]
  )

  const getSnapshot = () => {
    if (!enabled) {
      cacheRef.current = { key: "off", rect: null }
      return null
    }
    const next = readTargetRect(targetId)
    const key = rectCacheKey(targetId, next)
    if (cacheRef.current.key === key) return cacheRef.current.rect
    cacheRef.current = { key, rect: next }
    return next
  }

  return useSyncExternalStore(subscribe, getSnapshot, () => null)
}
