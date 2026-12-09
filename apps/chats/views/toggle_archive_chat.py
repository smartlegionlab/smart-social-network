from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect

from apps.chats.models.chat import Chat
from apps.chats.services.status_service import StatusService


@login_required
def toggle_archive_chat_view(request, chat_id):
    chat = get_object_or_404(Chat, id=chat_id, participants=request.user)

    if chat.is_deleted(request.user):
        messages.error(request, 'Cannot archive a deleted chat')
        return redirect('chats:active_chat_list')

    status = StatusService.toggle_archive(chat, request.user)
    messages.success(request, 'Chat archived' if status.is_archived else 'Chat unarchived')
    return redirect('chats:active_chat_list')
