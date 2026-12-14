"use client"

import { useEffect, useState, type RefObject } from "react"

import {
  resolveChartPlotSize,
  type ChartPlotSize,
} from "@/features/analysis/lib/chart-plot-layout"
import type { ChartSpec } from "@/features/analysis/types"
import { useIsMobile } from "@/hooks/use-mobile"

function useContainerWidth(ref: RefObject<HTMLElement | null>) {
  const [width, setWidth] = useState(0)

  useEffect(() => {
    const element = ref.current
    if (!element) return

    const update = () => {
      setWidth(Math.floor(element.getBoundingClientRect().width))
    }
    update()

    const observer = new ResizeObserver((entries) => {
      const next = entries[0]?.contentRect.width
      if (typeof next === "number") setWidth(Math.floor(next))
    })
    observer.observe(element)
    return () => observer.disconnect()
  }, [ref])

  return width
}

function useViewportHeight() {
  const [height, setHeight] = useState(800)

  useEffect(() => {
    const update = () => setHeight(window.innerHeight || 800)
    update()
    window.addEventListener("resize", update)
    return () => window.removeEventListener("resize", update)
  }, [])

  return height
}

/** Measured chart plot box driven by container width + viewport. */
export function useChartPlotSize(
  chart: ChartSpec,
  shellRef: RefObject<HTMLElement | null>
): ChartPlotSize {
  const containerWidth = useContainerWidth(shellRef)
  const isMobile = useIsMobile()
  const viewportHeight = useViewportHeight()

  return resolveChartPlotSize(
    chart,
    containerWidth,
    isMobile,
    viewportHeight
  )
}
