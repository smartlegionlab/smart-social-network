from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone

from apps.chats.services.chat_list_service import ChatListService


@login_required
def active_chat_list_view(request):
    page_obj, counts = ChatListService.get_page(request.user, kind='active', page_number=request.GET.get('page', 1))

    return render(request, 'chats/active_chat_list.html', {
        'page_obj': page_obj,
        'active_chats_count': counts['active'],
        'archived_chats_count': counts['archived'],
        'deleted_chats_count': counts['deleted'],
        'now': timezone.now(),
        'active_page': 'chats',
    })
