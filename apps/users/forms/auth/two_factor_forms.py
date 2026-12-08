from django import forms
from django.contrib.auth import authenticate
from django.core.exceptions import ValidationError


class Enable2FAForm(forms.Form):
    verification_code = forms.CharField(
        max_length=6,
        min_length=6,
        label='Verification code',
        widget=forms.TextInput(attrs={
            'class': 'uk-input app-token-input',
            'placeholder': '000000',
            'autocomplete': 'off',
            'inputmode': 'numeric',
        }),
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_verification_code(self):
        code = self.cleaned_data['verification_code']
        if not self.user.verify_totp(code):
            raise ValidationError('Invalid verification code.')
        return code


class Disable2FAForm(forms.Form):
    password = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'class': 'uk-input',
            'placeholder': 'Current password',
        }),
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_password(self):
        password = self.cleaned_data['password']
        user = authenticate(request=None, email=self.user.email, password=password)
        if not user:
            raise ValidationError('Invalid password.')
        return password


class TwoFactorLoginForm(forms.Form):
    code = forms.CharField(
        max_length=8,
        label='Authentication code',
        widget=forms.TextInput(attrs={
            'class': 'uk-input app-token-input',
            'placeholder': '000000',
            'autocomplete': 'off',
            'inputmode': 'numeric',
        }),
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_code(self):
        code = self.cleaned_data['code'].strip()
        if self.user.verify_totp(code):
            return code
        if self.user.verify_backup_code(code.upper()):
            return code
        raise ValidationError('Invalid authentication code.')
