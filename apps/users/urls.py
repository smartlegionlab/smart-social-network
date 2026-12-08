from django.conf import settings
from django.conf.urls.static import static
from django.urls import path

from apps.posts.views.post_api import PostView
from apps.users.views.api.v1.public_profile_list import UserPublicListView
from apps.users.views.auth.login import login_view
from apps.users.views.auth.logout import logout_view
from apps.users.views.auth.register import register_view
from apps.users.views.auth.two_factor import (
    two_factor_backup_codes,
    two_factor_disable,
    two_factor_manage,
    two_factor_setup,
    two_factor_verify,
)
from apps.users.views.auth.verify import resend_verification_view, verify_email_view
from apps.users.views.user.avatar.avatar_reset import user_avatar_reset_view
from apps.users.views.user.avatar.avatar_upload import user_avatar_upload_view
from apps.users.views.user.password.password_change import password_change_view
from apps.users.views.user.password.password_generate import password_generate_view
from apps.users.views.user.password.password_reset import password_forgot_view, password_reset_view
from apps.users.views.user.user_delete import user_delete_view
from apps.users.views.user.user_detail import user_detail_view
from apps.users.views.user.user_search import user_search
from apps.users.views.user.user_update import user_update_view

app_name = 'users'

urlpatterns = [
    path('profile/@<str:username>/', user_detail_view, name='user_detail'),
    path('', user_detail_view, name='current_user'),
    path('delete/', user_delete_view, name='user_delete'),
    path('search/', user_search, name='users_search'),
    path('update/', user_update_view, name='user_update'),
    path('avatar/reset/', user_avatar_reset_view, name='avatar_reset'),
    path('avatar/upload/', user_avatar_upload_view, name='avatar_upload'),
]

urlpatterns += [
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    path('register/', register_view, name='register'),
    path('register/confirm/resend/', resend_verification_view, name='resend_verification'),
    path('register/confirm/<str:token>/', verify_email_view, name='verify_email'),
    path('2fa/verify/', two_factor_verify, name='two_factor_verify'),
    path('2fa/setup/', two_factor_setup, name='two_factor_setup'),
    path('2fa/manage/', two_factor_manage, name='two_factor_manage'),
    path('2fa/disable/', two_factor_disable, name='two_factor_disable'),
    path('2fa/backup-codes/', two_factor_backup_codes, name='two_factor_backup_codes'),
    path('password/forgot/', password_forgot_view, name='password_forgot'),
    path('password/reset/<str:token>/', password_reset_view, name='password_reset'),
    path('password/change/', password_change_view, name='password_change'),
    path('password/generate/', password_generate_view, name='password_generate'),
]

urlpatterns += [
    path('api/public/users/', UserPublicListView.as_view(), name='api_public_user_list'),
    path('api/posts/<int:user_id>/', PostView.as_view(), name='api_post_list'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
