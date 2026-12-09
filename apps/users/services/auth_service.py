from django.contrib.auth import authenticate, login
from django.core.cache import cache
from django.urls import reverse
from django.utils.translation import activate

from apps.auth_logs.models import UserAuthLog
from apps.core.services.email_service import Email
from apps.core.utils.informers.request_info import RequestInfo
from apps.users.models import EmailVerificationToken, User

RESEND_LIMIT = 3
RESEND_WINDOW = 3600
STATUS_OK = 'ok'
STATUS_INVALID = 'invalid'
STATUS_INACTIVE = 'inactive'
STATUS_UNVERIFIED = 'unverified'
STATUS_TWO_FACTOR = 'two_factor'


class AuthService:

    @staticmethod
    def authenticate(request, email, password):
        return authenticate(request, email=email, password=password)

    @staticmethod
    def log_login(request, user):
        informer = RequestInfo(request)
        UserAuthLog.objects.create(user=user, ip=informer.ip, user_agent=informer.user_agent)

    @classmethod
    def start_session(cls, request, user):
        login(request, user)
        activate(user.language)
        request.session['django_language'] = user.language
        cls.log_login(request, user)

    @classmethod
    def login_status(cls, request, email, password, next_url=''):
        user = cls.authenticate(request, email, password)
        if user is None:
            return STATUS_INVALID, None

        if not user.is_active:
            return STATUS_INACTIVE, user

        if not user.is_email_verified:
            return STATUS_UNVERIFIED, user

        if user.is_2fa_enabled:
            request.session['2fa_user_id'] = user.id
            request.session['2fa_next_url'] = next_url
            return STATUS_TWO_FACTOR, user

        cls.start_session(request, user)
        return STATUS_OK, user

    @staticmethod
    def resend_key(email):
        return f'resend_verification_{email.lower()}'

    @classmethod
    def request_verification(cls, request, user):
        if cache.get(cls.resend_key(user.email), 0) >= RESEND_LIMIT:
            return False

        token = EmailVerificationToken.create_token(user)
        url = request.build_absolute_uri(reverse('users:verify_email', kwargs={'token': token.token}))
        Email.verification(to=user.email, username=user.first_name or user.email, url=url)
        cache.set(cls.resend_key(user.email), cache.get(cls.resend_key(user.email), 0) + 1, RESEND_WINDOW)
        return True

    @classmethod
    def confirm_email(cls, token_obj):
        user = token_obj.user
        if user.is_email_verified:
            token_obj.use_token()
            return False

        user.is_email_verified = True
        user.save(update_fields=['is_email_verified'])
        token_obj.use_token()
        cache.delete(cls.resend_key(user.email))
        Email.welcome(to=user.email, username=user.first_name or user.email)
        return True

    @staticmethod
    def find_user_by_email(email):
        return User.objects.filter(email__iexact=email).first()
