from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import render
from django.template.loader import render_to_string

from apps.users.services.account_service import AccountService


@login_required
def user_search(request):
    query = request.GET.get('q', '').strip()
    results = AccountService.search(query) if query else []
    page_obj = Paginator(results, 20).get_page(request.GET.get('page'))

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        html = render_to_string(
            'users/partials/user_search_results.html',
            {'users': page_obj, 'query': query},
            request,
        )
        return JsonResponse({'html': html})

    return render(request, 'users/user/search_users.html', {
        'users': page_obj,
        'query': query,
        'active_page': 'search',
    })
