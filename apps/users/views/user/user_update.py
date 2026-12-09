from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from apps.users.forms.user_form import UserEditForm


def build_city_choices(form):
    field = form.fields.get('city')
    if field is None:
        return [], ''
    choices = [
        (str(value), label)
        for value, label in field.choices
        if value
    ]
    current = ''
    if form.is_bound:
        current = str(form.data.get('city') or '')
    elif form.instance and form.instance.city_id:
        current = str(form.instance.city_id)
    return choices, current


@login_required
def user_update_view(request):
    form = UserEditForm(request.POST or None, instance=request.user)

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Your account has been successfully modified!')
        return redirect('users:current_user')

    city_choices, current_city = build_city_choices(form)

    return render(request, 'users/user/user_form.html', {
        'form': form,
        'active_page': 'settings',
        'city_choices': city_choices,
        'current_city': current_city,
    })
