from django import forms
from tinymce.widgets import TinyMCE
from django.utils import timezone

from apps.articles.models import Article, ArticleComment


class ArticleForm(forms.ModelForm):
    published_at = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(attrs={
            'type': 'datetime-local',
            'class': 'uk-input'
        }),
        input_formats=['%Y-%m-%dT%H:%M']
    )

    class Meta:
        model = Article
        fields = [
            'title',
            'image',
            'content',
            'style_class',
            'status',
            'published_at',
        ]
        widgets = {
            'content': TinyMCE(attrs={'cols': 80, 'rows': 30}),
            'style_class': forms.Select(attrs={'class': 'uk-select'}),
            'status': forms.Select(attrs={'class': 'uk-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field in self.fields:
            if not isinstance(self.fields[field].widget, (forms.CheckboxInput, forms.Select, TinyMCE)):
                self.fields[field].widget.attrs.update({'class': 'uk-input'})
            if self.fields[field].required:
                self.fields[field].label += ' *'

    def clean(self):
        cleaned_data = super().clean()
        published_at = cleaned_data.get('published_at')

        if published_at and published_at > timezone.now():
            cleaned_data['published_at'] = timezone.now()

        return cleaned_data



class ArticleCommentForm(forms.ModelForm):
    class Meta:
        model = ArticleComment
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'uk-input',
                'rows': 3,
                'placeholder': 'Write a comment...',
                'maxlength': '255',
            }),
        }
