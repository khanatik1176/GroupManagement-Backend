from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ChatFeedView, ChatPollViewSet, MessageViewSet

router = DefaultRouter()
router.register("messages", MessageViewSet, basename="message")
router.register("polls", ChatPollViewSet, basename="chat-poll")

urlpatterns = [
    path("feed/", ChatFeedView.as_view(), name="chat-feed"),
    path("", include(router.urls)),
]
