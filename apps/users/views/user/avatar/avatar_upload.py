from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect
from django.views.decorators.http import require_POST

from apps.users.utils.files.validate_images import validate_image

MAX_AVATAR_SIZE = 5 * 1024 * 1024


def is_ajax(request):
    return request.headers.get('X-Requested-With') == 'XMLHttpRequest'


@require_POST
@login_required
def user_avatar_upload_view(request):
    user = request.user
    avatar = request.FILES.get('avatar')

    if avatar is None:
        if is_ajax(request):
            return JsonResponse({'status': 'error', 'message': 'Choose an image file first.'}, status=400)
        messages.error(request, 'Choose an image file first.')
        return redirect('users:current_user')

    if avatar.size > MAX_AVATAR_SIZE:
        if is_ajax(request):
            return JsonResponse({'status': 'error', 'message': 'Image is larger than 5 MB.'}, status=400)
        messages.error(request, 'Image is larger than 5 MB.')
        return redirect('users:current_user')

    is_valid, error_message = validate_image(avatar)
    if not is_valid:
        if is_ajax(request):
            return JsonResponse({'status': 'error', 'message': error_message}, status=400)
        messages.error(request, error_message)
        return redirect('users:current_user')

    if user.avatar:
        user.avatar.delete(save=False)

    user.avatar = avatar
    user.save(update_fields=['avatar', 'updated_at'])

    if is_ajax(request):
        return JsonResponse({
            'status': 'success',
            'message': 'Avatar updated.',
            'avatar_url': user.get_avatar_url(),
        })

    messages.success(request, 'Avatar updated.')
    return redirect('users:current_user')
