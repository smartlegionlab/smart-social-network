from django.http import JsonResponse
from django.views.decorators.http import require_GET

from apps.admin_panel.decorators.superuser import superuser_required
from apps.core.utils.informers.system import SystemInfoMaster


@superuser_required
@require_GET
def system_info_update_view(request):
    return JsonResponse(SystemInfoMaster().as_dict())
