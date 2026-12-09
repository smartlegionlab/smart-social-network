from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect

from apps.chats.models.chat import Chat
from apps.chats.services.status_service import StatusService


@login_required
def chat_delete_view(request, chat_id):
    chat = get_object_or_404(Chat, id=chat_id, participants=request.user)
    deleted, removed = StatusService.delete_chat(chat, request.user)

    if not deleted:
        messages.warning(request, 'Chat is already deleted')
    elif removed:
        messages.success(request, 'Chat permanently deleted')
    else:
        messages.success(request, 'Chat deleted for you')

    return redirect('chats:active_chat_list')
