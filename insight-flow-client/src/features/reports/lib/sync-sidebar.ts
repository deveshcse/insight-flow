/** Snap sidebar open/close without the 200ms width tween (avoids Recharts thrash). */
export function withInstantSidebar(run: () => void) {
  const root = document.querySelector('[data-slot="sidebar-wrapper"]')
  if (!(root instanceof HTMLElement)) {
    run()
    return
  }
  root.setAttribute("data-sidebar-instant", "")
  run()
  // Drop the flag after the next paint — no setTimeout.
  requestAnimationFrame(() => {
    requestAnimationFrame(() => {
      root.removeAttribute("data-sidebar-instant")
    })
  })
}
