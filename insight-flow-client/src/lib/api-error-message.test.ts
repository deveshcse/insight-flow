import { AxiosError } from "axios"
import { describe, expect, it } from "vitest"

import { apiErrorMessage } from "@/lib/api-error-message"

function axiosError(data: unknown, status = 400): AxiosError {
  return new AxiosError("fail", "ERR", undefined, undefined, {
    status,
    statusText: "Error",
    headers: {},
    config: {} as never,
    data,
  })
}

describe("apiErrorMessage", () => {
  it("reads problem-details detail string", () => {
    expect(
      apiErrorMessage(
        axiosError({
          type: "urn:insightflow:problem:http_error",
          title: "Unauthorized",
          status: 401,
          detail: "Not authenticated",
          code: "http_error",
        }),
        "fallback"
      )
    ).toBe("Not authenticated")
  })

  it("prefers field errors over generic validation detail", () => {
    expect(
      apiErrorMessage(
        axiosError({
          detail: "One or more fields are invalid.",
          code: "validation_error",
          errors: [{ loc: ["body", "email"], msg: "value is not a valid email" }],
        }),
        "fallback"
      )
    ).toBe("value is not a valid email")
  })

  it("falls back to title when detail missing", () => {
    expect(
      apiErrorMessage(
        axiosError({ title: "Service Unavailable", status: 503 }),
        "fallback"
      )
    ).toBe("Service Unavailable")
  })

  it("surfaces network/CORS when there is no response", () => {
    const error = new AxiosError("Network Error")
    expect(apiErrorMessage(error, "fallback")).toContain("Unable to reach the server")
  })
})
