const STORAGE_KEY = "insightflow.product-tour.v1"

type ProductTourStorage = {
  completed: boolean
}

function readStorage(): ProductTourStorage | null {
  if (typeof window === "undefined") return null
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY)
    if (!raw) return null
    const parsed = JSON.parse(raw) as ProductTourStorage
    return typeof parsed?.completed === "boolean" ? parsed : null
  } catch {
    return null
  }
}

function writeStorage(value: ProductTourStorage) {
  if (typeof window === "undefined") return
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(value))
  } catch {
    // Ignore quota / private-mode failures; tour still works in-session.
  }
}

export function hasCompletedProductTour(): boolean {
  return readStorage()?.completed === true
}

export function markProductTourComplete() {
  writeStorage({ completed: true })
}

export function clearProductTourComplete() {
  writeStorage({ completed: false })
}
