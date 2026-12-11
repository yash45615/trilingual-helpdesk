
from collections import defaultdict, deque
from threading import Lock
from time import monotonic

from fastapi import HTTPException, Request, status

MAX_SUBMISSIONS = 5
WINDOW_SECONDS = 60

_requests: dict[str, deque[float]] = defaultdict(deque)
_lock = Lock()


def enforce_public_rate_limit(request: Request) -> None:
    client_ip = (
        request.client.host
        if request.client is not None
        else "unknown"
    )

    now = monotonic()
    cutoff = now - WINDOW_SECONDS

    with _lock:
        timestamps = _requests[client_ip]

        while timestamps and timestamps[0] <= cutoff:
            timestamps.popleft()

        if len(timestamps) >= MAX_SUBMISSIONS:
            retry_after = max(
                1,
                int(WINDOW_SECONDS - (now - timestamps[0])),
            )

            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many submissions. Please try again later.",
                headers={"Retry-After": str(retry_after)},
            )

        timestamps.append(now)
