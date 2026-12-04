"""Log how long each chat step takes: [Timing] <step>=<secs>s (read them in the Space logs)."""
import functools
import inspect
import time


def timed(step: str):
    def wrap(fn):
        if inspect.iscoroutinefunction(fn):
            @functools.wraps(fn)
            async def run_async(*a, **kw):
                t0 = time.perf_counter()
                try:
                    return await fn(*a, **kw)
                finally:
                    print(f"[Timing] {step}={time.perf_counter() - t0:.1f}s", flush=True)
            return run_async

        @functools.wraps(fn)
        def run(*a, **kw):
            t0 = time.perf_counter()
            try:
                return fn(*a, **kw)
            finally:
                print(f"[Timing] {step}={time.perf_counter() - t0:.1f}s", flush=True)
        return run
    return wrap
