from django.contrib import messages
from django.core.cache import cache
from django.urls import reverse

from apps.core.services.email_service import Email
from apps.users.models import PasswordResetToken, User

RESET_LIMIT = 3
RESET_WINDOW = 3600


class PasswordResetService:

    @staticmethod
    def _attempts_key(email):
        return f'password_reset_attempts_{email.lower()}'

    @classmethod
    def is_rate_limited(cls, email):
        return cache.get(cls._attempts_key(email), 0) >= RESET_LIMIT

    @classmethod
    def register_attempt(cls, email):
        key = cls._attempts_key(email)
        attempts = cache.get(key, 0) + 1
        cache.set(key, attempts, RESET_WINDOW)
        return attempts

    @classmethod
    def request_reset(cls, request, email):
        if cls.is_rate_limited(email):
            return False

        user = User.objects.filter(email__iexact=email, is_active=True).first()
        if user is not None:
            token = PasswordResetToken.create_token(user)
            reset_url = request.build_absolute_uri(
                reverse('users:password_reset', kwargs={'token': token.token})
            )
            Email.reset_password(to=user.email, username=user.first_name or user.email, url=reset_url)

        cls.register_attempt(email)
        return True

    @staticmethod
    def apply_new_password(token_obj, new_password):
        user = token_obj.user
        user.set_password(new_password)
        user.save(update_fields=['password', 'updated_at'])
        token_obj.use_token()
        return user
