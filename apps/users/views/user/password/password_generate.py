from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_GET

from apps.users.utils.password_generator import GeneratorCooldown, PasswordGenerator


@require_GET
@login_required
def password_generate_view(request):
    cooldown = GeneratorCooldown(request.user.id)
    password = PasswordGenerator.generate()
    next_delay = cooldown.register()

    return JsonResponse({'password': password, 'next_delay': next_delay})
