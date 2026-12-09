from django.contrib import messages
from django.db import IntegrityError
from django.shortcuts import redirect, render

from apps.users.forms.auth.register_form import RegisterForm
from apps.users.services.auth_service import AuthService


def register_view(request):
    if request.user.is_authenticated:
        return redirect('users:current_user')

    if request.method != 'POST':
        return render(request, 'users/auth/register_form.html', {'form': RegisterForm()})

    form = RegisterForm(request.POST)
    if not form.is_valid():
        return render(request, 'users/auth/register_form.html', {'form': form})

    try:
        user = form.save(commit=False)
        user.set_password(form.cleaned_data['password'])
        user.is_email_verified = False
        user.save()
    except IntegrityError:
        messages.error(request, 'This email is already registered.')
        return redirect('users:register')

    AuthService.request_verification(request, user)
    messages.success(request, f'{user.first_name}, registration complete. Check {user.email} to confirm the account.')
    return redirect('users:login')
