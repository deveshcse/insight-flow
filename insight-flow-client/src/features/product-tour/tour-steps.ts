export type ProductTourPlacement = "top" | "bottom" | "left" | "right" | "center"

export type ProductTourStep = {
  id: string
  title: string
  body: string
  /** Matches `[data-tour="…"]` when the control is on screen. */
  target?: string
  placement: ProductTourPlacement
}

/** First-run walkthrough aligned with Journey A / A2 in PROJECT-INTERNALS §16. */
export const PRODUCT_TOUR_STEPS: ProductTourStep[] = [
  {
    id: "welcome",
    title: "Welcome to InsightFlow",
    body: "A quick tour of how to go from a CSV to an answer, chart, and report. You can replay this anytime from Settings.",
    placement: "center",
  },
  {
    id: "attach",
    title: "Attach your data",
    body: "This is the document picker. Upload a CSV/PDF or choose one you already uploaded. Attachments travel with the chat.",
    target: "attach-uploader",
    placement: "right",
  },
  {
    id: "prepare",
    title: "Prepare columns",
    body: "After you attach a CSV, this sidebar profiles structure and columns. Add file context, confirm fields, choose empty-cell fills, then save.",
    target: "prepare-data-sheet",
    placement: "left",
  },
  {
    id: "ask",
    title: "Ask a question",
    body: "Type a question (or tap a starter) and submit. The agents stream the answer and charts into this chat.",
    target: "ask-composer",
    placement: "top",
  },
  {
    id: "add-to-report",
    title: "Pin charts to a report",
    body: "When a chart appears, use Add to Report on the card to snapshot it into a report you can revisit and export.",
    target: "add-to-report",
    placement: "left",
  },
  {
    id: "reports",
    title: "Open your reports",
    body: "Reports live in the sidebar. Create one with +, open a report for page or slide view, then export PDF when you’re ready.",
    target: "nav-reports",
    placement: "right",
  },
]

export const PRODUCT_TOUR_STEP_COUNT = PRODUCT_TOUR_STEPS.length
