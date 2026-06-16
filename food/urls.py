from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import FoodPollViewSet, FoodPostCommentViewSet, FoodPostViewSet

router = DefaultRouter()
router.register("posts", FoodPostViewSet, basename="food-post")
router.register("post-comments", FoodPostCommentViewSet, basename="food-post-comment")
router.register("polls", FoodPollViewSet, basename="food-poll")

urlpatterns = [
    path("", include(router.urls)),
]
