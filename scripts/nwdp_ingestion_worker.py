from __future__ import annotations

import os
import signal
import time

from waterjustice.nwdp_telemetry import ingest


stop_requested = False


def request_stop(signum, frame) -> None:
    global stop_requested
    stop_requested = True


def interval_seconds() -> int:
    try:
        value = int(os.getenv("NWDP_POLL_INTERVAL_SECONDS", "3600"))
    except ValueError:
        value = 3600
    return max(value, 60)


def main() -> int:
    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    interval = interval_seconds()
    print(f"NWDP ingestion worker started; interval={interval}s", flush=True)
    while not stop_requested:
        try:
            result = ingest()
            print(
                "NWDP ingestion success "
                f"records_seen={result.get('records_seen')} "
                f"records_inserted={result.get('records_inserted')} "
                f"status={result.get('status')}",
                flush=True,
            )
        except Exception as exc:
            print(f"NWDP ingestion failed: {exc}", flush=True)
        deadline = time.monotonic() + interval
        while not stop_requested and time.monotonic() < deadline:
            time.sleep(min(1.0, max(0.0, deadline - time.monotonic())))
    print("NWDP ingestion worker stopped", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
