from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import redirect

from apps.smart_password_manager.services import SmartPasswordService


@login_required
def smart_password_delete_view(request, smart_pass_id):
    try:
        SmartPasswordService.delete_smart_password(smart_pass_id, request.user)
        messages.success(request, 'Smart password deleted.')
    except ValidationError as error:
        messages.error(request, error.messages[0])
    return redirect('app_hub:smart_password_manager:smart_password_list')
