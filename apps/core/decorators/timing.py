import functools
import time

import logging

logger = logging.getLogger(__name__)


def timing_decorator(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        started_at = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            logger.debug('%s took %.3fs', func.__qualname__, time.perf_counter() - started_at)

    return wrapper
