import time
import threading
from functools import wraps
from rest_framework.response import Response
from rest_framework import status

class LoginRateLimiter:
    def __init__(self):
        self._lock = threading.Lock()
        self._attempts = {}

    def is_rate_limited(self, key, max_attempts=5, window_seconds=300):
        now = time.time()
        with self._lock:
            if key in self._attempts:
                attempts = [t for t in self._attempts[key] if now - t < window_seconds]
                if len(attempts) >= max_attempts:
                    return True
                attempts.append(now)
                self._attempts[key] = attempts
            else:
                self._attempts[key] = [now]
            return False

    def get_retry_after(self, key, window_seconds=300):
        with self._lock:
            if key in self._attempts:
                attempts = self._attempts[key]
                if attempts:
                    elapsed = time.time() - attempts[0]
                    remaining = max(0, int(window_seconds - elapsed))
                    return remaining
            return 0

login_rate_limiter = LoginRateLimiter()

def rate_limit_login(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        ip = request.META.get('REMOTE_ADDR', 'unknown')
        email = request.data.get('email', '')
        rate_limit_key = f"{ip}:{email}"

        if login_rate_limiter.is_rate_limited(rate_limit_key):
            retry_after = login_rate_limiter.get_retry_after(rate_limit_key)
            return Response({
                'error': 'Too many login attempts',
                'message': f'Please try again in {retry_after} seconds.',
                'retry_after': retry_after
            }, status=status.HTTP_429_TOO_MANY_REQUESTS)

        return view_func(request, *args, **kwargs)
    return _wrapped_view
