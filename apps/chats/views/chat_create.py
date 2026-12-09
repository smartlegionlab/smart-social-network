from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from apps.chats.services.chat_service import ChatService
from apps.users.models import User


@login_required
def start_private_chat_view(request, user_id):
    recipient = get_object_or_404(User, id=user_id)

    if recipient == request.user:
        messages.error(request, "You can't create a chat with yourself")
        return redirect('chats:active_chat_list')

    chat = ChatService.get_or_create_private_chat(request.user, recipient)
    return redirect('chats:chat_detail', chat_id=chat.id)


@login_required
def chat_create_view(request):
    if request.method == 'POST':
        chat, error = ChatService.create_chat_from_form(
            creator=request.user,
            participant_ids=request.POST.getlist('participants'),
            name=request.POST.get('name', '').strip(),
        )
        if error:
            messages.error(request, error)
            return redirect('chats:chat_create')

        if chat.is_group:
            messages.success(request, 'Group chat created')
        return redirect('chats:chat_detail', chat_id=chat.id)

    return render(request, 'chats/create_chat.html', {
        'users': request.user.friends.all(),
        'is_group_creation': True,
        'active_page': 'chats',
    })
