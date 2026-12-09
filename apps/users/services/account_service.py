from django.contrib.auth import update_session_auth_hash

from apps.users.models import User
from apps.users.utils.chats.chat_count import get_chats_count
from apps.users.utils.friends.incoming_requests import get_incoming_requests
from apps.users.utils.friends.outgoing_requests import get_outgoing_requests
from apps.users.utils.friends.user_friend_list import get_user_friends
from apps.users.utils.validators.age import calculate_age


class AccountService:

    @staticmethod
    def age(user):
        return calculate_age(user.date_of_birth)

    @staticmethod
    def friends(user):
        return get_user_friends(user)

    @staticmethod
    def friend_count(user):
        return AccountService.friends(user).count()

    @staticmethod
    def incoming_requests(user):
        return get_incoming_requests(user)

    @staticmethod
    def outgoing_requests(user):
        return get_outgoing_requests(user)

    @staticmethod
    def chats_count(user):
        return get_chats_count(user)

    @staticmethod
    def change_password(request, form):
        user = form.save()
        update_session_auth_hash(request, user)
        return user

    @staticmethod
    def delete_account(user):
        user.delete()

    @staticmethod
    def search(query):
        from django.db.models import Q, Value
        from django.db.models.functions import Concat

        return User.objects.annotate(
            full_name_search=Concat('first_name', Value(' '), 'last_name')
        ).filter(
            Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(username__icontains=query)
            | Q(full_name_search__icontains=query)
        ).order_by('first_name', 'last_name').distinct()
