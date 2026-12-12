import atexit
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable, Tuple

# Persistent thread pool so worker threads retain warm thread-local HTTPS sockets
# to Supabase across HTTP requests instead of repeating TCP/TLS handshakes per call.
_DB_EXECUTOR = ThreadPoolExecutor(max_workers=10, thread_name_prefix="briefready-db")
atexit.register(_DB_EXECUTOR.shutdown, False)


def run_parallel(*callables: Callable[[], Any]) -> Tuple[Any, ...]:
    """Execute zero-argument callables concurrently on the persistent I/O pool."""
    if len(callables) <= 1:
        return tuple(fn() for fn in callables)
    futures = [_DB_EXECUTOR.submit(fn) for fn in callables]
    return tuple(f.result() for f in futures)
