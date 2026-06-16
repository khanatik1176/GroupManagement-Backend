from django.contrib import admin
from django.urls import include, path

from chat.views import PollRegistryView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("api.urls")),
    path("api/auth/", include("accounts.urls")),
    path("api/chat/", include("chat.urls")),
    path("api/polls/registry/", PollRegistryView.as_view(), name="poll-registry"),
    path("api/food/", include("food.urls")),
    path("api/expenses/", include("expenses.urls")),
    path("api/treats/", include("treats.urls")),
]
