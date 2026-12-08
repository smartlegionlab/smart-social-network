from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import MaxLengthValidator

from apps.core.utils.checkers.checkers import check_phone_number
from apps.core.utils.forms import apply_uikit_classes
from apps.references.models.city import City
from apps.users.models import User


class BaseUserForm(forms.ModelForm):
    about_me = forms.CharField(
        widget=forms.Textarea,
        validators=[MaxLengthValidator(500)],
        required=False,
        label='About Me'
    )
    date_of_birth = forms.DateField(
        label='Date Of Birth',
        widget=forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d',),
        required=False,
    )
    city = forms.ModelChoiceField(
        required=False,
        widget=forms.Select(),
        queryset=City.objects.all(),
        label='City'
    )
    class Meta:
        model = User
        fields = [
            'email',
            'first_name',
            'last_name',
            'gender',
            'about_me',
            'date_of_birth',
            'phone',
            'city',
        ]
        labels = {
            'email': 'Email',
            'first_name': 'First Name',
            'last_name': 'Last Name',
            'gender': 'Gender',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            if self.fields[field].required:
                self.fields[field].label += ' *'
        apply_uikit_classes(self)

    def clean_phone(self):
        phone = self.cleaned_data.get('phone')
        if phone and not check_phone_number(phone):
            raise ValidationError('The phone number must start with 8 and contain 11 digits.')
        return phone
