import json

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods

from apps.smart_password_manager.models import SmartPassword


@login_required
@require_http_methods(['POST'])
def api_import_passwords(request):
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)

    added = 0
    skipped = 0
    invalid = 0

    data.pop('_metadata', None)

    for public_key, entry in data.items():
        if not isinstance(entry, dict):
            invalid += 1
            continue

        description = (entry.get('description') or '').strip()
        stored_key = entry.get('public_key', '')
        try:
            length = int(entry.get('length'))
        except (TypeError, ValueError):
            invalid += 1
            continue

        if not description or stored_key != public_key or length < 12 or length > 100:
            invalid += 1
            continue

        if SmartPassword.objects.filter(user=request.user, public_key=public_key).exists():
            skipped += 1
            continue

        SmartPassword.objects.create(
            user=request.user,
            description=description,
            length=length,
            public_key=public_key,
        )
        added += 1

    return JsonResponse({
        'success': True,
        'added': added,
        'skipped': skipped,
        'invalid': invalid,
        'total': added + skipped + invalid,
    })
