from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render

from apps.smart_password_manager.models import SmartPassword


@login_required
def smart_password_generate_view(request, smart_pass_id):
    smart_password = get_object_or_404(SmartPassword, id=smart_pass_id, user=request.user)
    return render(request, 'smart_password_manager/secret_phrase_form.html', {
        'smart_password': smart_password,
        'active_page': 'apps',
    })
