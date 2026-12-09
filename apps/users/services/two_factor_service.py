import base64
from io import BytesIO

import pyotp
import qrcode
from django.conf import settings


class TwoFactorService:

    INTERVAL = 30
    MAX_ATTEMPTS = 3

    @classmethod
    def issuer(cls):
        return getattr(settings, 'SITE_NAME', 'Smart Social Network')

    @classmethod
    def ensure_secret(cls, user):
        if not user.two_fa_secret:
            user.two_fa_secret = pyotp.random_base32()
            user.save(update_fields=['two_fa_secret'])
        return user.two_fa_secret

    @classmethod
    def provisioning_uri(cls, user):
        secret = cls.ensure_secret(user)
        totp = pyotp.TOTP(secret, interval=cls.INTERVAL)
        return totp.provisioning_uri(name=user.username or user.email, issuer_name=cls.issuer())

    @classmethod
    def qr_base64(cls, uri):
        qr = qrcode.QRCode(version=1, box_size=10, border=4)
        qr.add_data(uri)
        qr.make(fit=True)
        image = qr.make_image(fill_color='black', back_color='white')
        buffer = BytesIO()
        image.save(buffer, format='PNG')
        return base64.b64encode(buffer.getvalue()).decode()

    @staticmethod
    def attempts_key(user_id):
        return f'2fa_failed_attempts_{user_id}'

    @classmethod
    def remaining_attempts(cls, request, user_id):
        return cls.MAX_ATTEMPTS - request.session.get(cls.attempts_key(user_id), 0)

    @classmethod
    def register_failure(cls, request, user_id):
        key = cls.attempts_key(user_id)
        request.session[key] = request.session.get(key, 0) + 1
        return cls.MAX_ATTEMPTS - request.session[key]

    @classmethod
    def reset_attempts(cls, request, user_id):
        request.session.pop(cls.attempts_key(user_id), None)
