import time

from django.core.cache import cache
from smartpasslib import SmartPasswordMaster


class GeneratorCooldown:

    def __init__(self, user_id):
        self.cache_key = f'pwd_gen_{user_id}'
        self.state = cache.get(self.cache_key, {'last_time': 0, 'count': 0})

    @property
    def delay(self):
        count = self.state['count']
        if count == 0:
            return 5
        if count == 1:
            return 30
        return 60 * 2 ** (count - 2)

    @property
    def remaining(self):
        if self.state['count'] == 0:
            return 0
        elapsed = time.time() - self.state['last_time']
        return max(0, int(self.delay - elapsed))

    def register(self):
        cache.set(self.cache_key, {'last_time': time.time(), 'count': self.state['count'] + 1}, timeout=3600)
        return self.delay


class PasswordGenerator:

    LENGTH = 25

    @staticmethod
    def generate():
        return SmartPasswordMaster.generate_base_password(PasswordGenerator.LENGTH)
