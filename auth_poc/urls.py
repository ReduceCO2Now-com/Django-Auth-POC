from django.contrib import admin
from django.urls import include, path

from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from editor_accounts.views import (
    auth_current_user,
    create_editor_api,
    delete_editor_api,
    editors_api,
    home,
    site_admin,
)

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("django.contrib.auth.urls")),

    path("site-admin/", site_admin, name="site_admin"),
    path("", home, name="home"),

    path("api/auth/current-user/", auth_current_user, name="auth_current_user"),
    path("api/editors/", editors_api, name="editors_api"),
    path("api/editors/create/", create_editor_api, name="create_editor_api"),
    path("api/editors/<int:profile_id>/", delete_editor_api, name="delete_editor_api"),

    # DRF Spectacular API schema and documentation
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
]
