import base64
from io import BytesIO

import pyotp
import qrcode
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import activate
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.auth_logs.models import UserAuthLog
from apps.core.utils.informers.request_info import RequestInfo
from apps.users.forms.auth.two_factor_forms import Disable2FAForm, Enable2FAForm, TwoFactorLoginForm
from apps.users.models import User

MAX_ATTEMPTS = 3


def _build_qr_base64(uri):
    qr = qrcode.QRCode(version=1, box_size=10, border=4)
    qr.add_data(uri)
    qr.make(fit=True)
    image = qr.make_image(fill_color='black', back_color='white')
    buffer = BytesIO()
    image.save(buffer, format='PNG')
    return base64.b64encode(buffer.getvalue()).decode()


def _issuer():
    return getattr(settings, 'SITE_NAME', 'Smart Social Network')


@never_cache
@require_http_methods(['GET', 'POST'])
def two_factor_verify(request):
    user_id = request.session.get('2fa_user_id')

    if not user_id:
        messages.error(request, 'Session expired. Sign in again.')
        return redirect('users:login')

    user = get_object_or_404(User, id=user_id)
    attempts_key = f'2fa_failed_attempts_{user_id}'
    failed_attempts = request.session.get(attempts_key, 0)

    if failed_attempts >= MAX_ATTEMPTS:
        request.session.pop('2fa_user_id', None)
        request.session.pop('2fa_next_url', None)
        request.session.pop(attempts_key, None)
        messages.error(request, 'Too many failed attempts. Sign in again.')
        return redirect('users:login')

    if request.method == 'POST':
        form = TwoFactorLoginForm(user, request.POST)
        if form.is_valid():
            request.session.pop('2fa_user_id', None)
            request.session.pop(attempts_key, None)
            next_url = request.session.pop('2fa_next_url', '')

            login(request, user)
            activate(user.language)
            request.session['django_language'] = user.language
            informer = RequestInfo(request)
            UserAuthLog.objects.create(
                user=user,
                ip=informer.ip,
                user_agent=informer.user_agent,
            )
            messages.success(request, f'{user.full_name}, welcome back!')
            return redirect(next_url or 'users:current_user')

        failed_attempts += 1
        request.session[attempts_key] = failed_attempts
        remaining = MAX_ATTEMPTS - failed_attempts
        if remaining > 0:
            messages.error(request, f'Invalid code. Attempts left: {remaining}.')
            form = TwoFactorLoginForm(user)
        else:
            request.session.pop('2fa_user_id', None)
            request.session.pop('2fa_next_url', None)
            request.session.pop(attempts_key, None)
            messages.error(request, 'Invalid code. Sign in again.')
            return redirect('users:login')
    else:
        form = TwoFactorLoginForm(user)

    return render(request, 'users/auth/two_factor/auth_2fa.html', {
        'form': form,
        'remaining_attempts': MAX_ATTEMPTS - request.session.get(attempts_key, 0),
        'max_attempts': MAX_ATTEMPTS,
    })


@login_required
@require_http_methods(['GET', 'POST'])
def two_factor_setup(request):
    user = User.objects.get(id=request.user.id)

    if user.is_2fa_enabled:
        messages.warning(request, 'Two-factor authentication is already enabled.')
        return redirect('users:two_factor_manage')

    if not user.two_fa_secret:
        user.two_fa_secret = pyotp.random_base32()
        user.save(update_fields=['two_fa_secret'])

    totp = pyotp.TOTP(user.two_fa_secret, interval=30)
    account_name = user.username or user.email
    uri = totp.provisioning_uri(name=account_name, issuer_name=_issuer())

    if request.method == 'POST':
        form = Enable2FAForm(user, request.POST)
        if form.is_valid():
            user.enable_2fa(user.two_fa_secret)
            request.session['backup_codes'] = user.generate_backup_codes()
            request.session['backup_codes_shown'] = False
            messages.success(request, 'Two-factor authentication enabled.')
            return redirect('users:two_factor_backup_codes')
    else:
        form = Enable2FAForm(user)

    return render(request, 'users/auth/two_factor/two_factor_setup.html', {
        'form': form,
        'qr_code': _build_qr_base64(uri),
        'secret': user.two_fa_secret,
        'active_page': '2fa',
    })


@login_required
def two_factor_backup_codes(request):
    backup_codes = request.session.get('backup_codes', [])
    if not backup_codes or request.session.get('backup_codes_shown'):
        return redirect('users:two_factor_manage')

    request.session['backup_codes_shown'] = True
    return render(request, 'users/auth/two_factor/two_factor_backup_codes.html', {
        'backup_codes': backup_codes,
        'active_page': '2fa',
    })


@login_required
@require_http_methods(['GET', 'POST'])
def two_factor_manage(request):
    user = request.user

    if request.method == 'POST' and 'regenerate_backup_codes' in request.POST:
        if not user.is_2fa_enabled:
            messages.error(request, 'Enable two-factor authentication first.')
            return redirect('users:two_factor_setup')
        request.session['backup_codes'] = user.generate_backup_codes()
        request.session['backup_codes_shown'] = False
        messages.success(request, 'New backup codes generated.')
        return redirect('users:two_factor_backup_codes')

    return render(request, 'users/auth/two_factor/two_factor_manage.html', {
        'is_2fa_enabled': user.is_2fa_enabled,
        'has_backup_codes': bool(user.backup_codes),
        'codes_left': len(user.backup_codes or []),
        'active_page': '2fa',
    })


@login_required
@require_http_methods(['GET', 'POST'])
def two_factor_disable(request):
    user = request.user

    if not user.is_2fa_enabled:
        messages.warning(request, 'Two-factor authentication is not enabled.')
        return redirect('users:two_factor_manage')

    if request.method == 'POST':
        form = Disable2FAForm(user, request.POST)
        if form.is_valid():
            user.disable_2fa()
            request.session.pop('backup_codes', None)
            request.session.pop('backup_codes_shown', None)
            messages.success(request, 'Two-factor authentication disabled.')
            return redirect('users:user_update')
    else:
        form = Disable2FAForm(user)

    return render(request, 'users/auth/two_factor/two_factor_disable.html', {
        'form': form,
        'active_page': '2fa',
    })
