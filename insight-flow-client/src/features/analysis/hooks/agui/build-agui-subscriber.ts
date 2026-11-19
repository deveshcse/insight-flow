import { createCustomEventHandler } from "./subscriber-custom"
import { createLifecycleHandlers } from "./subscriber-lifecycle"
import { createStepsToolsHandlers } from "./subscriber-steps-tools"
import type { SubscriberDeps } from "./types"

/** Compose AG-UI event handlers that mirror the SSE stream into live UI state. */
export function buildAguiSubscriber(deps: SubscriberDeps) {
  return {
    ...createLifecycleHandlers(deps),
    ...createStepsToolsHandlers(deps),
    ...createCustomEventHandler(deps),
  }
}
