from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect

from apps.users.services.account_service import AccountService


@login_required
def user_delete_view(request):
    try:
        AccountService.delete_account(request.user)
        messages.success(request, 'Account deleted.')
    except Exception:
        messages.error(request, 'Something went wrong while deleting the account.')
    return redirect('users:login')
