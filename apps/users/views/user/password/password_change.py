from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from apps.users.forms.change_password_form import UserPasswordChangeForm
from apps.users.services.account_service import AccountService
from apps.users.utils.password_generator import GeneratorCooldown


@login_required
def password_change_view(request):
    if request.method == 'POST':
        form = UserPasswordChangeForm(user=request.user, data=request.POST)
        if form.is_valid():
            AccountService.change_password(request, form)
            messages.success(request, 'Password updated.')
            return redirect('users:current_user')
    else:
        form = UserPasswordChangeForm(user=request.user)

    cooldown = GeneratorCooldown(request.user.id)

    return render(request, 'users/auth/password/password_change_form.html', {
        'form': form,
        'generate_blocked': cooldown.remaining > 0,
        'generate_remaining': cooldown.remaining,
        'active_page': 'password',
    })
