from django import forms
from django.core.exceptions import ValidationError


class PasswordForgotForm(forms.Form):
    email = forms.EmailField(
        label='Email',
        max_length=150,
        widget=forms.EmailInput(attrs={
            'class': 'uk-input',
            'placeholder': 'you@example.com',
            'autocomplete': 'email',
        }),
    )


class ResetPasswordForm(forms.Form):
    new_password1 = forms.CharField(
        label='New password',
        widget=forms.PasswordInput(attrs={
            'class': 'uk-input',
            'autocomplete': 'new-password',
        }),
    )
    new_password2 = forms.CharField(
        label='Confirm new password',
        widget=forms.PasswordInput(attrs={
            'class': 'uk-input',
            'autocomplete': 'new-password',
        }),
    )

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('new_password1')
        confirm = cleaned_data.get('new_password2')
        if password and confirm and password != confirm:
            raise ValidationError('Passwords do not match.')
        if password and len(password) < 8:
            raise ValidationError('Password must contain at least 8 characters.')
        return cleaned_data
