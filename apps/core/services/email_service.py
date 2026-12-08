from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags

import logging

logger = logging.getLogger(__name__)


class EmailService:

    @staticmethod
    def send_template(subject, template, context, to):
        recipients = [to] if isinstance(to, str) else list(to)
        payload = {'site_name': getattr(settings, 'SITE_NAME', 'Smart Social Network')}
        payload.update(context)
        try:
            html_body = render_to_string(template, payload)
            send_mail(
                subject=subject,
                message=strip_tags(html_body),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=recipients,
                fail_silently=False,
                html_message=html_body,
            )
            logger.info('Email "%s" sent to %s', subject, recipients)
            return True
        except Exception as error:
            logger.error('Failed to send email "%s" to %s: %s', subject, recipients, error)
            return False


class Email:

    @staticmethod
    def verification(to, username, url):
        return EmailService.send_template(
            subject='Confirm your email',
            template='emails/verification.html',
            context={'username': username, 'verification_url': url},
            to=to,
        )

    @staticmethod
    def welcome(to, username):
        return EmailService.send_template(
            subject='Welcome to Smart Social Network',
            template='emails/welcome.html',
            context={'username': username},
            to=to,
        )

    @staticmethod
    def reset_password(to, username, url):
        return EmailService.send_template(
            subject='Password recovery',
            template='emails/password_reset.html',
            context={'username': username, 'reset_url': url},
            to=to,
        )

    @staticmethod
    def notification(to, title, message, action_url=None):
        return EmailService.send_template(
            subject=title,
            template='emails/notification.html',
            context={'title': title, 'message': message, 'action_url': action_url},
            to=to,
        )
