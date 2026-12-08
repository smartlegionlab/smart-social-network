from django import forms

WIDGET_CLASSES = (
    (forms.Select, 'uk-select'),
    (forms.SelectMultiple, 'uk-select'),
    (forms.Textarea, 'uk-textarea'),
    (forms.CheckboxInput, 'uk-checkbox'),
    (forms.CheckboxSelectMultiple, 'uk-checkbox'),
    (forms.RadioSelect, 'uk-radio'),
    (forms.FileInput, 'uk-form-file'),
)


def widget_class(widget):
    for widget_type, css_class in WIDGET_CLASSES:
        if isinstance(widget, widget_type):
            return css_class
    return 'uk-input'


def apply_uikit_classes(form):
    for field in form.fields.values():
        current = field.widget.attrs.get('class', '')
        css_class = widget_class(field.widget)
        if css_class not in current.split():
            field.widget.attrs['class'] = f'{current} {css_class}'.strip()
    return form
