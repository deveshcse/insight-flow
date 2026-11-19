import { create } from "zustand"

export type ReportViewMode = "page" | "slide"

type ReportUiState = {
  viewMode: ReportViewMode
  /** Current slide index for the active report (0-based). */
  slideIndex: number
  setViewMode: (mode: ReportViewMode) => void
  setSlideIndex: (index: number) => void
  resetForReport: () => void
}

/** In-memory report presentation state (page/slide + slide cursor). */
export const useReportUiStore = create<ReportUiState>((set) => ({
  viewMode: "page",
  slideIndex: 0,
  setViewMode: (viewMode) => set({ viewMode }),
  setSlideIndex: (slideIndex) => set({ slideIndex }),
  resetForReport: () => set({ viewMode: "page", slideIndex: 0 }),
}))
