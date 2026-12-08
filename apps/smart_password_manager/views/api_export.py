from datetime import datetime

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods

from apps.smart_password_manager.models import SmartPassword


@login_required
@require_http_methods(['GET'])
def api_export_passwords(request):
    passwords = SmartPassword.objects.filter(user=request.user)
    export_data = {
        '_metadata': {
            'exported_at': datetime.now().isoformat(),
            'app_name': 'Smart Social Network',
            'app_type': 'Web',
            'lib_name': 'smartpasslib',
            'count': passwords.count(),
        },
    }
    for password in passwords:
        export_data[password.public_key] = {
            'public_key': password.public_key,
            'description': password.description,
            'length': password.length,
        }
    return JsonResponse(export_data, json_dumps_params={'indent': 2})
