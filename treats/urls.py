from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import TreatRecordViewSet

router = DefaultRouter()
router.register("records", TreatRecordViewSet, basename="treat-record")

urlpatterns = [
    path("", include(router.urls)),
]
