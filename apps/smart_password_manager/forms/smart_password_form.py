from django import forms
from django.core.exceptions import ValidationError

from apps.core.utils.forms import apply_uikit_classes
from apps.smart_password_manager.models import SmartPassword


class SmartPasswordForm(forms.ModelForm):
    secret_phrase = forms.CharField(
        max_length=255,
        label='Secret phrase',
        widget=forms.PasswordInput(attrs={'autocomplete': 'off'}),
        help_text='Minimum 12 characters.',
    )
    length = forms.IntegerField(
        min_value=12,
        max_value=100,
        label='Password length',
        initial=16,
    )

    class Meta:
        model = SmartPassword
        fields = ['description', 'secret_phrase', 'length']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        apply_uikit_classes(self)

    def clean_secret_phrase(self):
        secret_phrase = self.cleaned_data['secret_phrase']
        if len(secret_phrase) < 12:
            raise ValidationError('Secret phrase must be at least 12 characters.')
        return secret_phrase
