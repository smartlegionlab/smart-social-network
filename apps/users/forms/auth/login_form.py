from django import forms

from apps.core.utils.forms import apply_uikit_classes


class LoginForm(forms.Form):
    email = forms.EmailField(
        max_length=150,
        label='Email',
        widget=forms.EmailInput(attrs={
            'placeholder': 'you@example.com',
            'autocomplete': 'email',
        }),
        error_messages={'required': 'Email is required!'},
    )
    password = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Password',
            'autocomplete': 'current-password',
        }),
        error_messages={'required': 'Password is required!'},
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        apply_uikit_classes(self)
