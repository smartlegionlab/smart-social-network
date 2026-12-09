from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.users.models import EmailVerificationToken
from apps.users.services.auth_service import AuthService


@never_cache
def verify_email_view(request, token):
    token_obj = get_object_or_404(EmailVerificationToken, token=token)

    if token_obj.is_used:
        messages.error(request, 'This confirmation link has already been used.')
        return redirect('users:login')

    if not token_obj.is_valid():
        token_obj.delete()
        messages.error(request, 'This confirmation link has expired. Request a new one.')
        return redirect('users:resend_verification')

    if AuthService.confirm_email(token_obj):
        messages.success(request, 'Email confirmed. You can sign in now.')
    else:
        messages.info(request, 'Email is already confirmed. You can sign in.')
    return redirect('users:login')


@require_http_methods(['GET', 'POST'])
def resend_verification_view(request):
    email = request.POST.get('email') or request.GET.get('email')

    if not email:
        messages.error(request, 'Email address is required.')
        return redirect('users:login')

    user = AuthService.find_user_by_email(email)
    if user is None:
        messages.error(request, 'No account with this email address.')
        return redirect('users:login')

    if user.is_email_verified:
        messages.info(request, 'This email is already confirmed. You can sign in.')
        return redirect('users:login')

    if not AuthService.request_verification(request, user):
        messages.error(request, 'Too many requests. Try again in an hour.')
        return redirect('users:login')

    messages.success(request, f'Confirmation email sent to {user.email}.')
    return redirect('users:login')
