import { jsPDF } from "jspdf"

import { getReport } from "@/features/reports/api/reports"
import {
  captureReportChartImages,
  type CapturedReportChart,
} from "@/features/reports/lib/capture-report-charts"
import type { ReportDetail, ReportItem } from "@/features/reports/types"

const PAGE_MARGIN = 40

function sanitizeFilename(title: string): string {
  const cleaned = title
    .trim()
    .replace(/[^\w\s-]+/g, "")
    .replace(/\s+/g, "-")
    .slice(0, 80)
  return cleaned || "report"
}

function ensureSpace(doc: jsPDF, y: number, needed: number): number {
  const pageHeight = doc.internal.pageSize.getHeight()
  if (y + needed <= pageHeight - PAGE_MARGIN) return y
  doc.addPage()
  return PAGE_MARGIN
}

function appendWrappedText(
  doc: jsPDF,
  text: string,
  y: number,
  options: {
    fontSize: number
    fontStyle: "normal" | "bold"
    color: number
    lineHeight: number
  }
): number {
  const maxWidth = doc.internal.pageSize.getWidth() - PAGE_MARGIN * 2
  doc.setFont("helvetica", options.fontStyle)
  doc.setFontSize(options.fontSize)
  doc.setTextColor(options.color)
  const lines = doc.splitTextToSize(text, maxWidth) as string[]
  let cursor = y
  for (const line of lines) {
    cursor = ensureSpace(doc, cursor, options.lineHeight)
    doc.text(line, PAGE_MARGIN, cursor)
    cursor += options.lineHeight
  }
  return cursor
}

function appendReportItem(
  doc: jsPDF,
  item: ReportItem,
  capture: CapturedReportChart | undefined,
  startY: number
): number {
  let y = startY

  if (item.question) {
    y = appendWrappedText(doc, item.question, y, {
      fontSize: 12,
      fontStyle: "bold",
      color: 20,
      lineHeight: 16,
    })
    y += 4
  }

  if (item.title) {
    y = appendWrappedText(doc, item.title, y, {
      fontSize: item.question ? 10 : 12,
      fontStyle: item.question ? "normal" : "bold",
      color: item.question ? 90 : 20,
      lineHeight: 14,
    })
    y += 4
  }

  if (item.document_name) {
    y = appendWrappedText(doc, `From ${item.document_name}`, y, {
      fontSize: 9,
      fontStyle: "normal",
      color: 120,
      lineHeight: 12,
    })
    y += 8
  } else if (item.title) {
    y += 4
  }

  if (!capture) {
    y = ensureSpace(doc, y, 16)
    doc.setFont("helvetica", "normal")
    doc.setFontSize(10)
    doc.setTextColor(120)
    doc.text("Chart could not be rendered.", PAGE_MARGIN, y)
    return y + 24
  }

  const contentWidth = doc.internal.pageSize.getWidth() - PAGE_MARGIN * 2
  const imageHeight = (capture.height / capture.width) * contentWidth
  y = ensureSpace(doc, y, imageHeight + 8)
  doc.addImage(
    capture.dataUrl,
    "PNG",
    PAGE_MARGIN,
    y,
    contentWidth,
    imageHeight
  )
  return y + imageHeight + 28
}

function buildPdfDocument(
  report: ReportDetail,
  captures: CapturedReportChart[]
): jsPDF {
  const doc = new jsPDF({ unit: "pt", format: "a4" })
  const captureByItemId = new Map(
    captures.map((capture) => [capture.itemId, capture])
  )
  let y = PAGE_MARGIN

  y = appendWrappedText(doc, report.title, y, {
    fontSize: 18,
    fontStyle: "bold",
    color: 20,
    lineHeight: 22,
  })
  y += 8

  doc.setFont("helvetica", "normal")
  doc.setFontSize(10)
  doc.setTextColor(110)
  doc.text(
    `${report.items.length} chart${report.items.length === 1 ? "" : "s"}`,
    PAGE_MARGIN,
    y
  )
  y += 28

  if (report.items.length === 0) {
    doc.setTextColor(90)
    doc.text("This report has no charts yet.", PAGE_MARGIN, y)
    return doc
  }

  for (const item of report.items) {
    y = appendReportItem(doc, item, captureByItemId.get(item.id), y)
  }

  return doc
}

/** Fetch report, capture live chart visuals, and download a PDF. */
export async function exportReportPdf(reportId: string): Promise<void> {
  const report = await getReport(reportId)
  const captures = await captureReportChartImages(report.items)
  const doc = buildPdfDocument(report, captures)
  doc.save(`${sanitizeFilename(report.title)}.pdf`)
}
