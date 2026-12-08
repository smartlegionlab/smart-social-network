import logging

from django.core.exceptions import ValidationError
from django.db import DatabaseError, transaction
from smartpasslib.masters.smart_password_master import SmartPasswordMaster

from apps.smart_password_manager.models import SmartPassword

logger = logging.getLogger(__name__)

MIN_LENGTH = 12
MAX_LENGTH = 100


class SmartPasswordService:

    @staticmethod
    def get_user_smart_passwords(user):
        try:
            return SmartPassword.objects.filter(user=user).order_by('-created_at')
        except DatabaseError as error:
            logger.error('Database error listing smart passwords for user %s: %s', user.id, error)
            return SmartPassword.objects.none()

    @staticmethod
    @transaction.atomic
    def create_smart_password(user, description, public_key, length):
        description = (description or '').strip()
        public_key = (public_key or '').strip()
        length = int(length)

        if not description:
            raise ValidationError('Description is required.')
        if not public_key:
            raise ValidationError('Public key is required.')
        if length < MIN_LENGTH or length > MAX_LENGTH:
            raise ValidationError(f'Password length must be between {MIN_LENGTH} and {MAX_LENGTH}.')

        if SmartPassword.objects.filter(user=user, public_key=public_key, length=length).exists():
            raise ValidationError('A password with this secret phrase already exists.')

        try:
            return SmartPassword.objects.create(
                user=user,
                description=description,
                length=length,
                public_key=public_key,
            )
        except DatabaseError as error:
            logger.error('Database error creating smart password for user %s: %s', user.id, error)
            raise ValidationError('Database error occurred.')

    @staticmethod
    @transaction.atomic
    def delete_smart_password(smart_pass_id, user):
        smart_password = SmartPassword.objects.filter(id=smart_pass_id, user=user).first()
        if smart_password is None:
            raise ValidationError('Smart password not found or permission denied.')
        smart_password.delete()
        return True

    @staticmethod
    def generate_password(smart_pass_id, user, secret_phrase):
        smart_password = SmartPassword.objects.filter(id=smart_pass_id, user=user).first()
        if smart_password is None:
            raise ValidationError('Smart password not found or permission denied.')

        if not SmartPasswordMaster.check_public_key(
            secret=secret_phrase,
            public_key=smart_password.public_key,
        ):
            raise ValidationError('Incorrect secret phrase.')

        return SmartPasswordMaster.generate_smart_password(
            secret=secret_phrase,
            length=max(MIN_LENGTH, min(smart_password.length, MAX_LENGTH)),
        )
