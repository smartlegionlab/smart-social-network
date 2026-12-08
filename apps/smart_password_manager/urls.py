from django.urls import path

from apps.smart_password_manager.views.api_create import api_create_smart_password
from apps.smart_password_manager.views.api_export import api_export_passwords
from apps.smart_password_manager.views.api_import import api_import_passwords
from apps.smart_password_manager.views.smart_password_create import smart_password_create_view
from apps.smart_password_manager.views.smart_password_delete import smart_password_delete_view
from apps.smart_password_manager.views.smart_password_generate import smart_password_generate_view
from apps.smart_password_manager.views.smart_password_list import smart_password_list_view
from apps.smart_password_manager.views.smart_password_update import smart_password_update_view

app_name = 'smart_password_manager'

urlpatterns = [
    path('', smart_password_list_view, name='smart_password_list'),
    path('create/', smart_password_create_view, name='smart_password_create'),
    path('<int:smart_pass_id>/update/', smart_password_update_view, name='smart_password_update'),
    path('<int:smart_pass_id>/delete/', smart_password_delete_view, name='smart_password_delete'),
    path('<int:smart_pass_id>/generate/', smart_password_generate_view, name='smart_password_generate'),
    path('api/create/', api_create_smart_password, name='api_create'),
    path('api/export/', api_export_passwords, name='api_export'),
    path('api/import/', api_import_passwords, name='api_import'),
]
