from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.utils.translation import activate
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters

from apps.auth_logs.models import UserAuthLog
from apps.core.utils.informers.request_info import RequestInfo
from apps.users.forms.auth.login_form import LoginForm
from apps.users.models import User


@sensitive_post_parameters('password')
@csrf_protect
@never_cache
def login_view(request):
    if request.user.is_authenticated:
        return redirect('users:current_user')

    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            user = authenticate(request, email=email, password=password)

            if user is None:
                messages.error(request, 'Invalid email or password!')
                return render(request, 'users/auth/login_form.html', {'form': form})

            if not user.is_active:
                messages.error(request, 'Account is blocked. Contact the administrator.')
                return redirect('users:login')

            if not user.is_email_verified:
                resend_url = reverse('users:resend_verification')
                messages.error(request, mark_safe(
                    'Confirm your email address first. '
                    f'Check the inbox of {user.email} or '
                    f'<a class="uk-link" href="{resend_url}?email={user.email}">request a new link</a>.'
                ))
                return redirect('users:login')

            if user.is_2fa_enabled:
                request.session['2fa_user_id'] = user.id
                request.session['2fa_next_url'] = request.POST.get('next') or request.GET.get('next') or ''
                return redirect('users:two_factor_verify')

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
            next_url = request.POST.get('next') or request.GET.get('next')
            return redirect(next_url or 'users:current_user')

        messages.error(request, 'Please correct the errors below.')
    else:
        form = LoginForm()

    return render(request, 'users/auth/login_form.html', {'form': form})
