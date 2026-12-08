from django.contrib import messages
from django.core.cache import cache
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core.services.email_service import Email
from apps.users.models import EmailVerificationToken, User

RESEND_LIMIT = 3
RESEND_WINDOW = 3600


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

    user = token_obj.user

    if user.is_email_verified:
        token_obj.use_token()
        messages.info(request, 'Email is already confirmed. You can sign in.')
        return redirect('users:login')

    user.is_email_verified = True
    user.save(update_fields=['is_email_verified'])
    token_obj.use_token()
    cache.delete(f'resend_verification_{user.email.lower()}')

    Email.welcome(to=user.email, username=user.first_name or user.email)
    messages.success(request, 'Email confirmed. You can sign in now.')
    return redirect('users:login')


@require_http_methods(['GET', 'POST'])
def resend_verification_view(request):
    email = request.POST.get('email') or request.GET.get('email')

    if not email:
        messages.error(request, 'Email address is required.')
        return redirect('users:login')

    cache_key = f'resend_verification_{email.lower()}'
    attempts = cache.get(cache_key, 0)

    if attempts >= RESEND_LIMIT:
        messages.error(request, 'Too many requests. Try again in an hour.')
        return redirect('users:login')

    user = User.objects.filter(email__iexact=email).first()
    if user is None:
        messages.error(request, 'No account with this email address.')
        return redirect('users:login')

    if user.is_email_verified:
        messages.info(request, 'This email is already confirmed. You can sign in.')
        return redirect('users:login')

    token = EmailVerificationToken.create_token(user)
    verification_url = request.build_absolute_uri(
        reverse('users:verify_email', kwargs={'token': token.token})
    )
    Email.verification(
        to=user.email,
        username=user.first_name or user.email,
        url=verification_url,
    )
    cache.set(cache_key, attempts + 1, RESEND_WINDOW)
    messages.success(request, f'Confirmation email sent to {user.email}.')
    return redirect('users:login')
