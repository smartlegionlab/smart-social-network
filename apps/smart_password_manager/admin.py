from django.contrib import admin

from apps.smart_password_manager.models import SmartPassword


@admin.register(SmartPassword)
class SmartPasswordAdmin(admin.ModelAdmin):
    list_display = ('description', 'user', 'length', 'created_at', 'updated_at')
    search_fields = ('description', 'user__email', 'user__first_name', 'user__last_name')
    list_filter = ('length', 'created_at')
    ordering = ('-created_at',)
