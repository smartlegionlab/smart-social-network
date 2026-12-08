from django.contrib import messages
from django.db import IntegrityError
from django.shortcuts import redirect, render
from django.urls import reverse

from apps.core.services.email_service import Email
from apps.users.forms.auth.register_form import RegisterForm
from apps.users.models import EmailVerificationToken


def register_view(request):
    if request.user.is_authenticated:
        return redirect('users:current_user')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            try:
                user = form.save(commit=False)
                user.set_password(form.cleaned_data['password'])
                user.is_email_verified = False
                user.save()

                token = EmailVerificationToken.create_token(user)
                verification_url = request.build_absolute_uri(
                    reverse('users:verify_email', kwargs={'token': token.token})
                )
                Email.verification(
                    to=user.email,
                    username=user.first_name or user.email,
                    url=verification_url,
                )
                messages.success(
                    request,
                    f'{user.first_name}, registration complete. Check {user.email} to confirm the account.'
                )
                return redirect('users:login')
            except IntegrityError:
                messages.error(request, 'This email is already registered.')
                return redirect('users:register')
    else:
        form = RegisterForm()

    return render(request, 'users/auth/register_form.html', {'form': form})
