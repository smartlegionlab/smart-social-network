from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator

from apps.core.utils.checkers.checkers import check_phone_number
from apps.core.utils.forms import apply_uikit_classes
from apps.references.models.city import City
from apps.users.models import User


class BaseAdminUserForm(forms.ModelForm):
    about_me = forms.CharField(
        widget=forms.Textarea,
        required=False,
        label='About Me'
    )
    date_of_birth = forms.DateField(
        label='Date Of Birth',
        widget=forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d', ),
        required=False,
    )
    city = forms.ModelChoiceField(
        required=False,
        widget=forms.Select(),
        queryset=City.objects.all(),
        label='City'
    )
    telegram_chat_id = forms.IntegerField(
        required=False,
        label='Telegram Chat ID',
        validators=[
            MinValueValidator(1),
            MaxValueValidator(9999999999999999999)
        ],
        widget=forms.TextInput(attrs={'maxlength': '18'})
    )

    class Meta:
        model = User
        fields = [
            'email', 'first_name', 'last_name', 'gender', 'about_me', 'date_of_birth',
            'phone', 'telegram_chat_id', 'city', 'is_test',
            'is_active', 'is_staff', 'is_superuser'
        ]
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        apply_uikit_classes(self)
        for field_name, field in self.fields.items():
            if field_name in ('is_active', 'is_staff', 'is_superuser', 'is_test'):
                field.widget.attrs['class'] = 'uk-checkbox'
            if field.required:
                field.label += ' *'

    def clean_phone(self):
        phone = self.cleaned_data.get('phone')
        if phone and not check_phone_number(phone):
            raise ValidationError('The phone number must start with 8 and contain 11 digits.')
        return phone
