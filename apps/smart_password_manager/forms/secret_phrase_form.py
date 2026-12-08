from django import forms
from django.core.exceptions import ValidationError

from apps.core.utils.forms import apply_uikit_classes


class SecretPhraseForm(forms.Form):
    secret_phrase = forms.CharField(
        max_length=255,
        label='Secret phrase',
        widget=forms.PasswordInput(attrs={'autocomplete': 'off'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        apply_uikit_classes(self)

    def clean_secret_phrase(self):
        secret_phrase = self.cleaned_data['secret_phrase']
        if len(secret_phrase) < 12:
            raise ValidationError('Secret phrase must be at least 12 characters.')
        return secret_phrase
