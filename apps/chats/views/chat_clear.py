from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect

from apps.chats.models.chat import Chat
from apps.chats.services.status_service import StatusService


@login_required
def chat_clear_view(request, chat_id):
    chat = get_object_or_404(Chat, id=chat_id, participants=request.user)
    StatusService.clear_chat(chat, request.user)
    return redirect('chats:chat_detail', chat_id=chat.id)
