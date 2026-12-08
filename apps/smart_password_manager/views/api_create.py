import json

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods

from apps.smart_password_manager.services import SmartPasswordService


@login_required
@require_http_methods(['POST'])
def api_create_smart_password(request):
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)

    try:
        smart_password = SmartPasswordService.create_smart_password(
            user=request.user,
            description=data.get('description', ''),
            public_key=data.get('public_key', ''),
            length=data.get('length', 16),
        )
    except (ValidationError, ValueError, TypeError) as error:
        message = error.messages[0] if isinstance(error, ValidationError) else str(error)
        return JsonResponse({'error': message}, status=400)

    return JsonResponse({
        'success': True,
        'id': smart_password.id,
        'description': smart_password.description,
        'length': smart_password.length,
    })
