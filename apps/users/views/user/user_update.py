from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from apps.users.forms.user_form import UserEditForm


@login_required
def user_update_view(request):
    form = UserEditForm(request.POST or None, instance=request.user)

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Your account has been successfully modified!')
        return redirect('users:current_user')

    return render(request, 'users/user/user_form.html', {
        'form': form,
        'active_page': 'settings',
    })
