from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from apps.smart_password_manager.forms.smart_password_update import SmartPasswordUpdateForm
from apps.smart_password_manager.models import SmartPassword


@login_required
def smart_password_update_view(request, smart_pass_id):
    smart_password = get_object_or_404(SmartPassword, id=smart_pass_id, user=request.user)
    form = SmartPasswordUpdateForm(request.POST or None, instance=smart_password)

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Smart password updated.')
        return redirect('app_hub:smart_password_manager:smart_password_list')

    return render(request, 'smart_password_manager/smart_password_update.html', {
        'form': form,
        'smart_password': smart_password,
        'active_page': 'apps',
    })
