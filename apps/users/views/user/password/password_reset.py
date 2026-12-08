from django.contrib import messages
from django.core.cache import cache
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core.services.email_service import Email
from apps.users.forms.auth.password_forms import PasswordForgotForm, ResetPasswordForm
from apps.users.models import PasswordResetToken, User

RESET_LIMIT = 3
RESET_WINDOW = 3600


@never_cache
@require_http_methods(['GET', 'POST'])
def password_forgot_view(request):
    if request.user.is_authenticated:
        return redirect('users:current_user')

    if request.method == 'POST':
        form = PasswordForgotForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            cache_key = f'password_reset_attempts_{email.lower()}'
            attempts = cache.get(cache_key, 0)

            if attempts >= RESET_LIMIT:
                messages.error(request, 'Too many requests. Try again in an hour.')
                return redirect('users:login')

            user = User.objects.filter(email__iexact=email, is_active=True).first()
            if user is not None:
                token = PasswordResetToken.create_token(user)
                reset_url = request.build_absolute_uri(
                    reverse('users:password_reset', kwargs={'token': token.token})
                )
                Email.reset_password(
                    to=user.email,
                    username=user.first_name or user.email,
                    url=reset_url,
                )

            cache.set(cache_key, attempts + 1, RESET_WINDOW)
            messages.info(
                request,
                'If an account with this address exists, a recovery link has been sent.'
            )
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
            user = token_obj.user
            user.set_password(form.cleaned_data['new_password1'])
            user.save(update_fields=['password', 'updated_at'])
            token_obj.use_token()
            messages.success(request, 'Password updated. Sign in with the new password.')
            return redirect('users:login')
    else:
        form = ResetPasswordForm()

    return render(request, 'users/auth/password/password_reset_form.html', {'form': form})
