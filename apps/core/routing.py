from django.urls import path, re_path

from apps.chats import consumers as chat_consumers
from apps.core import consumers

websocket_urlpatterns = [
    path('ws/counters/', consumers.ActivityIndicatorConsumer.as_asgi()),
    re_path(r'ws/chat/(?P<chat_id>\w+)/$', chat_consumers.ChatConsumer.as_asgi()),
    re_path(r'ws/notifications/$', consumers.NotificationConsumer.as_asgi()),
]
