from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.users.forms.auth.password_forms import PasswordForgotForm, ResetPasswordForm
from apps.users.models import PasswordResetToken
from apps.users.services.password_service import PasswordResetService


@never_cache
@require_http_methods(['GET', 'POST'])
def password_forgot_view(request):
    if request.user.is_authenticated:
        return redirect('users:current_user')

    if request.method == 'POST':
        form = PasswordForgotForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            if PasswordResetService.request_reset(request, email):
                messages.info(request, 'If an account with this address exists, a recovery link has been sent.')
            else:
                messages.error(request, 'Too many requests. Try again in an hour.')
            return redirect('users:login')
    else:
        form = PasswordForgotForm()

    return render(request, 'users/auth/password/password_forgot_form.html', {'form': form})


@require_http_methods(['GET', 'POST'])
def password_reset_view(request, token):
    token_obj = get_object_or_404(PasswordResetToken, token=token)

    if token_obj.is_used:
        messages.error(request, 'This recovery link has already been used.')
        return redirect('users:login')

    if not token_obj.is_valid():
        token_obj.delete()
        messages.error(request, 'This recovery link has expired.')
        return redirect('users:password_forgot')

    if request.method == 'POST':
        form = ResetPasswordForm(request.POST)
        if form.is_valid():
            PasswordResetService.apply_new_password(token_obj, form.cleaned_data['new_password1'])
            messages.success(request, 'Password updated. Sign in with the new password.')
            return redirect('users:login')
    else:
        form = ResetPasswordForm()

    return render(request, 'users/auth/password/password_reset_form.html', {'form': form})
