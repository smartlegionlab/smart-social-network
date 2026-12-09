from django import template

from apps.notices.models import UserNotice

register = template.Library()


@register.simple_tag
def get_notices_count(user_id):
    if not user_id:
        return 0
    return UserNotice.objects.filter(recipient_id=user_id, is_read=False).count()
