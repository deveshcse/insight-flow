"use client"

import { createElement } from "react"
import { createRoot } from "react-dom/client"
import html2canvas from "html2canvas-pro"

import {
  EXPORT_CHART_HEIGHT_PX,
  EXPORT_CHART_WIDTH_PX,
  ExportChartFrame,
} from "@/features/reports/components/export-chart-frame"
import type { ReportItem } from "@/features/reports/types"

export type CapturedReportChart = {
  itemId: string
  dataUrl: string
  width: number
  height: number
}

function wait(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

async function waitForChartPaint(mount: HTMLElement) {
  await wait(0)
  await new Promise<void>((resolve) =>
    requestAnimationFrame(() => requestAnimationFrame(() => resolve()))
  )
  for (let attempt = 0; attempt < 30; attempt += 1) {
    const svg = mount.querySelector("svg")
    const table = mount.querySelector("table")
    if (svg || table) {
      const bounds = (svg || table)!.getBoundingClientRect()
      if (bounds.width > 0 && bounds.height > 0) {
        await wait(200)
        return
      }
    }
    await wait(50)
  }
}

/** Offscreen-render each report chart and return PNG data URLs. */
export async function captureReportChartImages(
  items: ReportItem[]
): Promise<CapturedReportChart[]> {
  const host = document.createElement("div")
  host.setAttribute("aria-hidden", "true")
  host.style.cssText = [
    "position:fixed",
    "left:0",
    "top:0",
    `width:${EXPORT_CHART_WIDTH_PX}px`,
    "opacity:0",
    "pointer-events:none",
    "z-index:0",
    "background:#ffffff",
  ].join(";")
  document.body.appendChild(host)

  const captures: CapturedReportChart[] = []
  try {
    for (const item of items) {
      const mount = document.createElement("div")
      mount.style.cssText = [
        `width:${EXPORT_CHART_WIDTH_PX}px`,
        `min-height:${EXPORT_CHART_HEIGHT_PX}px`,
        "background:#ffffff",
        "box-sizing:border-box",
      ].join(";")
      host.appendChild(mount)

      const root = createRoot(mount)
      root.render(createElement(ExportChartFrame, { chart: item.chart }))

      await waitForChartPaint(mount)

      const canvas = await html2canvas(mount, {
        backgroundColor: "#ffffff",
        scale: 2,
        logging: false,
        useCORS: true,
        width: EXPORT_CHART_WIDTH_PX,
        height: Math.max(mount.scrollHeight, EXPORT_CHART_HEIGHT_PX),
        windowWidth: EXPORT_CHART_WIDTH_PX,
        windowHeight: Math.max(mount.scrollHeight, EXPORT_CHART_HEIGHT_PX),
      })

      if (canvas.width <= 0 || canvas.height <= 0) {
        throw new Error("Chart capture produced an empty image")
      }

      captures.push({
        itemId: item.id,
        dataUrl: canvas.toDataURL("image/png"),
        width: canvas.width,
        height: canvas.height,
      })

      root.unmount()
      mount.remove()
    }
  } finally {
    host.remove()
  }

  return captures
}
