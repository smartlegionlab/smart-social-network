from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect

from apps.chats.models.chat import Chat
from apps.chats.services.status_service import StatusService


@login_required
def restore_archived_chat_view(request, chat_id):
    chat = get_object_or_404(Chat, id=chat_id, participants=request.user)

    try:
        status = StatusService.get_status(chat, request.user)
    except Exception:
        messages.error(request, 'Chat status not found')
        return redirect('chats:archived_chat_list')

    if not status.is_archived:
        messages.warning(request, 'Chat is not archived')
        return redirect('chats:archived_chat_list')

    StatusService.toggle_archive(chat, request.user)
    messages.success(request, 'Chat restored')
    return redirect('chats:active_chat_list')
