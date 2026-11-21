"""Compare DB-backed GET latency with cache warm vs disabled / cold."""

from __future__ import annotations

import json
import statistics
import time
import uuid
from urllib.error import HTTPError
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:8000/api"
N = 15
ENDPOINTS = [
    "/documents",
    "/analysis/conversations",
    "/reports",
    "/settings/llm-credentials",
]


def request_json(
    method: str,
    path: str,
    *,
    token: str | None = None,
    payload: dict | None = None,
) -> tuple[int, object, float]:
    data = None if payload is None else json.dumps(payload).encode()
    headers: dict[str, str] = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = Request(BASE + path, data=data, headers=headers, method=method)
    t0 = time.perf_counter()
    try:
        with urlopen(req, timeout=60) as resp:
            raw = resp.read()
            status = resp.status
    except HTTPError as exc:
        raw = exc.read()
        status = exc.code
        ms = (time.perf_counter() - t0) * 1000
        detail = raw.decode(errors="replace")[:300]
        raise RuntimeError(f"{method} {path} -> {status}: {detail}") from exc
    ms = (time.perf_counter() - t0) * 1000
    body: object = None
    if raw:
        body = json.loads(raw.decode())
    return status, body, ms


def timed_gets(token: str, path: str, count: int) -> list[float]:
    samples: list[float] = []
    for _ in range(count):
        status, _, ms = request_json("GET", path, token=token)
        if status != 200:
            raise RuntimeError(f"GET {path} -> {status}")
        samples.append(ms)
    return samples


def summarize(label: str, samples: list[float]) -> None:
    print(
        f"{label:28} n={len(samples):2d}  "
        f"avg={statistics.mean(samples):7.2f}ms  "
        f"p50={statistics.median(samples):7.2f}ms  "
        f"min={min(samples):6.2f}ms  "
        f"max={max(samples):7.2f}ms"
    )


def main() -> None:
    email = f"bench-cache-{uuid.uuid4().hex[:10]}@example.com"
    password = "BenchCache123!"
    status, body, _ = request_json(
        "POST",
        "/auth/register",
        payload={"email": email, "password": password, "name": "Bench"},
    )
    if status not in (200, 201):
        raise RuntimeError(f"register failed: {status} {body}")
    assert isinstance(body, dict)
    token = str(body["access_token"])
    print(f"registered {email}")

    status, _, _ = request_json(
        "POST", "/reports", token=token, payload={"title": "Bench report"}
    )
    print(f"seed report -> {status}")

    print("\n=== WARM REPEATS (cache hits if enabled in running API) ===")
    warm: dict[str, list[float]] = {}
    for path in ENDPOINTS:
        timed_gets(token, path, 1)
        samples = timed_gets(token, path, N)
        warm[path] = samples
        summarize(path, samples)

    print("\n=== AFTER WRITE (forces reports invalidate; others may stay warm) ===")
    after_write: dict[str, list[float]] = {p: [] for p in ENDPOINTS}
    for i in range(5):
        status, report, _ = request_json(
            "POST", "/reports", token=token, payload={"title": f"tmp-{i}"}
        )
        assert status in (200, 201) and isinstance(report, dict)
        for path in ENDPOINTS:
            after_write[path].extend(timed_gets(token, path, 1))
        rid = report["id"]
        request_json("DELETE", f"/reports/{rid}", token=token)

    for path in ENDPOINTS:
        summarize(path, after_write[path])

    print("\n=== SUMMARY (avg ms) ===")
    print(f"{'endpoint':28} {'warm':>10} {'after_write':>12} {'delta':>10}")
    for path in ENDPOINTS:
        w = statistics.mean(warm[path])
        c = statistics.mean(after_write[path])
        print(f"{path:28} {w:9.2f}ms {c:11.2f}ms {c - w:9.2f}ms")


if __name__ == "__main__":
    main()
