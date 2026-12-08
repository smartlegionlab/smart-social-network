from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def smart_password_create_view(request):
    return render(request, 'smart_password_manager/smart_password_form.html', {
        'active_page': 'apps',
    })
