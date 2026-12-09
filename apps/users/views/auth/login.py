from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters

from apps.users.forms.auth.login_form import LoginForm
from apps.users.services.auth_service import (
    STATUS_INACTIVE,
    STATUS_INVALID,
    STATUS_OK,
    STATUS_TWO_FACTOR,
    STATUS_UNVERIFIED,
    AuthService,
)
from apps.users.services.two_factor_service import TwoFactorService


@sensitive_post_parameters('password')
@csrf_protect
@never_cache
def login_view(request):
    if request.user.is_authenticated:
        return redirect('users:current_user')

    if request.method != 'POST':
        return render(request, 'users/auth/login_form.html', {'form': LoginForm()})

    form = LoginForm(request.POST)
    if not form.is_valid():
        messages.error(request, 'Please correct the errors below.')
        return render(request, 'users/auth/login_form.html', {'form': form})

    next_url = request.POST.get('next') or request.GET.get('next') or ''
    status, user = AuthService.login_status(
        request,
        form.cleaned_data['email'],
        form.cleaned_data['password'],
        next_url,
    )

    if status == STATUS_INVALID:
        messages.error(request, 'Invalid email or password!')
        return render(request, 'users/auth/login_form.html', {'form': form})

    if status == STATUS_INACTIVE:
        messages.error(request, 'Account is blocked. Contact the administrator.')
        return redirect('users:login')

    if status == STATUS_UNVERIFIED:
        resend_url = reverse('users:resend_verification')
        messages.error(request, mark_safe(
            'Confirm your email address first. '
            f'Check the inbox of {user.email} or '
            f'<a class="uk-link" href="{resend_url}?email={user.email}">request a new link</a>.'
        ))
        return redirect('users:login')

    if status == STATUS_TWO_FACTOR:
        return redirect('users:two_factor_verify')

    TwoFactorService.reset_attempts(request, user.id)
    messages.success(request, f'{user.full_name}, welcome back!')
    return redirect(next_url or 'users:current_user')
