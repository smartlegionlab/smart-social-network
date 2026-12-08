from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect
from django.templatetags.static import static
from django.views.decorators.http import require_POST


@require_POST
@login_required
def user_avatar_reset_view(request):
    user = request.user

    if user.avatar:
        user.avatar.delete(save=False)

    user.avatar = None
    user.save(update_fields=['avatar', 'updated_at'])
    default_url = static('users/images/default_avatar.png')

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'status': 'success',
            'message': 'Default avatar restored.',
            'avatar_url': default_url,
        })

    return redirect('users:current_user')
