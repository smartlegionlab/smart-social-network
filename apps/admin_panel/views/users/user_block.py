from django.contrib import messages
from django.shortcuts import redirect, get_object_or_404
from django.utils.http import url_has_allowed_host_and_scheme

from apps.admin_panel.decorators.superuser import superuser_required
from apps.users.models import User


@superuser_required
def user_block_view(request, pk):
    profile = get_object_or_404(User, pk=pk)
    profile.is_active = not profile.is_active
    profile.save()

    if profile.is_active:
        messages.success(request, f'Profile "{profile.full_name}" is active!')
    else:
        messages.success(request, f'Profile "{profile.full_name}" is inactive!')

    referer = request.META.get('HTTP_REFERER')
    if referer and url_has_allowed_host_and_scheme(
        referer,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(referer)
    return redirect('admin_panel:admin_user_list')
