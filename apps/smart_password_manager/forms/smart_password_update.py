from django import forms
from django.core.validators import MaxValueValidator, MinValueValidator

from apps.core.utils.forms import apply_uikit_classes
from apps.smart_password_manager.models import SmartPassword


class SmartPasswordUpdateForm(forms.ModelForm):
    length = forms.IntegerField(
        min_value=12,
        max_value=100,
        label='Password length',
        initial=16,
        validators=[
            MinValueValidator(12),
            MaxValueValidator(100),
        ],
    )

    class Meta:
        model = SmartPassword
        fields = ['description', 'length']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        apply_uikit_classes(self)
