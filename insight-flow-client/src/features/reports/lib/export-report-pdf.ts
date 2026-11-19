import { jsPDF } from "jspdf"
import autoTable from "jspdf-autotable"

import type { ChartSpec } from "@/features/analysis/types"
import { getReport } from "@/features/reports/api/reports"
import type { ReportDetail, ReportItem } from "@/features/reports/types"

const PAGE_MARGIN = 40
const MAX_TABLE_ROWS = 40

function sanitizeFilename(title: string): string {
  const cleaned = title
    .trim()
    .replace(/[^\w\s-]+/g, "")
    .replace(/\s+/g, "-")
    .slice(0, 80)
  return cleaned || "report"
}

function cellText(value: unknown): string {
  if (value == null) return ""
  if (typeof value === "number") {
    return Number.isFinite(value) ? String(value) : ""
  }
  return String(value)
}

function chartColumns(chart: ChartSpec): string[] {
  const first = chart.data[0]
  if (!first) return []
  return Object.keys(first)
}

function ensureSpace(doc: jsPDF, y: number, needed: number): number {
  const pageHeight = doc.internal.pageSize.getHeight()
  if (y + needed <= pageHeight - PAGE_MARGIN) return y
  doc.addPage()
  return PAGE_MARGIN
}

function appendChartTable(
  doc: jsPDF,
  chart: ChartSpec,
  startY: number
): number {
  const columns = chartColumns(chart)
  if (columns.length === 0 || chart.data.length === 0) {
    doc.setFontSize(10)
    doc.setTextColor(100)
    doc.text("No chart data.", PAGE_MARGIN, startY)
    return startY + 16
  }

  const rows = chart.data.slice(0, MAX_TABLE_ROWS).map((row) =>
    columns.map((column) => cellText(row[column]))
  )

  autoTable(doc, {
    startY,
    head: [columns],
    body: rows,
    margin: { left: PAGE_MARGIN, right: PAGE_MARGIN },
    styles: { fontSize: 8, cellPadding: 3 },
    headStyles: { fillColor: [40, 40, 40], textColor: 255 },
  })

  const table = (
    doc as jsPDF & {
      lastAutoTable?: { finalY: number }
    }
  ).lastAutoTable

  let y = (table?.finalY ?? startY) + 8
  if (chart.data.length > MAX_TABLE_ROWS) {
    y = ensureSpace(doc, y, 14)
    doc.setFontSize(9)
    doc.setTextColor(100)
    doc.text(
      `Showing first ${MAX_TABLE_ROWS} of ${chart.data.length} rows.`,
      PAGE_MARGIN,
      y
    )
    y += 14
  }
  return y
}

function appendReportItem(doc: jsPDF, item: ReportItem, startY: number): number {
  let y = ensureSpace(doc, startY, 48)

  if (item.question) {
    doc.setFont("helvetica", "bold")
    doc.setFontSize(12)
    doc.setTextColor(20)
    const questionLines = doc.splitTextToSize(
      item.question,
      doc.internal.pageSize.getWidth() - PAGE_MARGIN * 2
    )
    doc.text(questionLines, PAGE_MARGIN, y)
    y += questionLines.length * 16 + 4
  }

  if (item.title) {
    y = ensureSpace(doc, y, 18)
    doc.setFont("helvetica", item.question ? "normal" : "bold")
    doc.setFontSize(item.question ? 10 : 12)
    doc.setTextColor(item.question ? 90 : 20)
    const titleLines = doc.splitTextToSize(
      item.title,
      doc.internal.pageSize.getWidth() - PAGE_MARGIN * 2
    )
    doc.text(titleLines, PAGE_MARGIN, y)
    y += titleLines.length * 14 + 6
  }

  y = ensureSpace(doc, y, 14)
  doc.setFont("helvetica", "normal")
  doc.setFontSize(9)
  doc.setTextColor(110)
  doc.text(`Chart: ${item.chart.type}`, PAGE_MARGIN, y)
  y += 12

  return appendChartTable(doc, item.chart, y) + 18
}

function buildPdfDocument(report: ReportDetail): jsPDF {
  const doc = new jsPDF({ unit: "pt", format: "a4" })
  let y = PAGE_MARGIN

  doc.setFont("helvetica", "bold")
  doc.setFontSize(18)
  doc.setTextColor(20)
  const titleLines = doc.splitTextToSize(
    report.title,
    doc.internal.pageSize.getWidth() - PAGE_MARGIN * 2
  )
  doc.text(titleLines, PAGE_MARGIN, y)
  y += titleLines.length * 22 + 8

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
    y = appendReportItem(doc, item, y)
  }

  return doc
}

/** Fetch report detail and download a PDF of its charts as data tables. */
export async function exportReportPdf(reportId: string): Promise<void> {
  const report = await getReport(reportId)
  const doc = buildPdfDocument(report)
  doc.save(`${sanitizeFilename(report.title)}.pdf`)
}
