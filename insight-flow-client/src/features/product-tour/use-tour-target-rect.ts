"use client"

import { useEffect, useState } from "react"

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

/** Tracks the spotlight target’s viewport box; null when missing or off-screen. */
export function useTourTargetRect(targetId: string | undefined, enabled: boolean) {
  const [rect, setRect] = useState<TourTargetRect | null>(null)

  useEffect(() => {
    if (!enabled) {
      setRect(null)
      return
    }

    const update = () => setRect(readTargetRect(targetId))
    update()

    window.addEventListener("resize", update)
    window.addEventListener("scroll", update, true)
    const intervalId = window.setInterval(update, 400)

    return () => {
      window.removeEventListener("resize", update)
      window.removeEventListener("scroll", update, true)
      window.clearInterval(intervalId)
    }
  }, [targetId, enabled])

  return rect
}
