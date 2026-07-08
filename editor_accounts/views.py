from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, render

from drf_spectacular.utils import OpenApiExample, OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import EditorProfile, Locale


def home(request):
    return render(request, "home.html")


def user_is_superuser_or_editor(user):
    if not user.is_authenticated:
        return False

    if user.is_superuser:
        return True

    return hasattr(user, "editor_profile")


def user_is_superuser(user):
    return user.is_authenticated and user.is_superuser


@extend_schema(
    responses={
        200: OpenApiResponse(
            description="Current authenticated user and editor permissions."
        )
    }
)
@api_view(["GET"])
def auth_current_user(request):
    user = request.user

    if not user.is_authenticated:
        return Response(
            {
                "is_authenticated": False,
                "username": None,
                "is_superuser": False,
                "is_editor": False,
                "locales": [],
            }
        )

    is_editor = hasattr(user, "editor_profile")

    locales = []
    if is_editor:
        locales = [
            {
                "code": locale.code,
                "name": locale.name,
            }
            for locale in user.editor_profile.locales.all().order_by("code")
        ]

    return Response(
        {
            "is_authenticated": True,
            "username": user.username,
            "email": user.email,
            "is_superuser": user.is_superuser,
            "is_editor": is_editor,
            "locales": locales,
        }
    )


@extend_schema(
    methods=["GET"],
    responses={
        200: OpenApiResponse(description="Editors grouped by locale."),
        403: OpenApiResponse(description="Superuser access required."),
    },
)
@extend_schema(
    methods=["POST"],
    request={
        "application/json": {
            "type": "object",
            "properties": {
                "username": {"type": "string"},
                "email": {"type": "string"},
                "password": {"type": "string"},
                "locales": {
                    "type": "array",
                    "items": {"type": "string"},
                },
            },
            "required": ["username", "password", "locales"],
        }
    },
    responses={
        201: OpenApiResponse(description="Editor created."),
        400: OpenApiResponse(description="Invalid input."),
        403: OpenApiResponse(description="Superuser access required."),
    },
    examples=[
        OpenApiExample(
            "Create German and Spanish editor",
            value={
                "username": "editor_eu",
                "email": "",
                "password": "test-password-change-me",
                "locales": ["de", "es"],
            },
            request_only=True,
        )
    ],
)
@api_view(["GET", "POST"])
def editors_api(request):
    if not user_is_superuser(request.user):
        return Response(
            {"detail": "You do not have permission to access this resource."},
            status=status.HTTP_403_FORBIDDEN,
        )

    if request.method == "GET":
        locales = (
            Locale.objects
            .prefetch_related("editor_profiles__user")
            .order_by("code")
        )

        data = []

        for locale in locales:
            editors = []

            for profile in locale.editor_profiles.all():
                editors.append(
                    {
                        "profile_id": profile.id,
                        "user_id": profile.user.id,
                        "username": profile.user.username,
                        "email": profile.user.email,
                    }
                )

            data.append(
                {
                    "code": locale.code,
                    "name": locale.name,
                    "editors": editors,
                }
            )

        return Response({"locales": data})

    username = request.data.get("username", "").strip()
    email = request.data.get("email", "").strip()
    password = request.data.get("password", "")
    locale_codes = request.data.get("locales", [])

    if not username:
        return Response(
            {"detail": "Username is required."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if not password:
        return Response(
            {"detail": "Password is required."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if not isinstance(locale_codes, list):
        return Response(
            {"detail": "Locales must be a list."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    User = get_user_model()

    if User.objects.filter(username=username).exists():
        return Response(
            {"detail": "A user with this username already exists."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    locales = list(Locale.objects.filter(code__in=locale_codes))

    found_locale_codes = {locale.code for locale in locales}
    missing_locale_codes = sorted(set(locale_codes) - found_locale_codes)

    if missing_locale_codes:
        return Response(
            {
                "detail": "One or more locales do not exist.",
                "missing_locales": missing_locale_codes,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    user = User.objects.create_user(
        username=username,
        email=email,
        password=password,
    )

    editor_profile = EditorProfile.objects.create(user=user)
    editor_profile.locales.set(locales)

    return Response(
        {
            "profile_id": editor_profile.id,
            "user_id": user.id,
            "username": user.username,
            "email": user.email,
            "locales": [
                {
                    "code": locale.code,
                    "name": locale.name,
                }
                for locale in editor_profile.locales.all().order_by("code")
            ],
        },
        status=status.HTTP_201_CREATED,
    )


@extend_schema(
    responses={
        200: OpenApiResponse(description="Editor deleted."),
        403: OpenApiResponse(description="Superuser access required."),
        404: OpenApiResponse(description="Editor profile not found."),
    }
)
@api_view(["DELETE"])
def delete_editor_api(request, profile_id):
    if not user_is_superuser(request.user):
        return Response(
            {"detail": "You do not have permission to access this resource."},
            status=status.HTTP_403_FORBIDDEN,
        )

    editor_profile = get_object_or_404(EditorProfile, id=profile_id)
    user = editor_profile.user

    username = user.username

    editor_profile.delete()
    user.delete()

    return Response(
        {
            "deleted": True,
            "username": username,
        }
    )


@login_required
def site_admin(request):
    if not user_is_superuser_or_editor(request.user):
        return HttpResponseForbidden("You do not have permission to access this page.")

    editor_profiles = (
        EditorProfile.objects
        .select_related("user")
        .prefetch_related("locales")
        .order_by("user__username")
    )

    locales = Locale.objects.prefetch_related("editor_profiles__user").order_by("code")

    current_user_locales = []
    if hasattr(request.user, "editor_profile"):
        current_user_locales = request.user.editor_profile.locales.all().order_by("code")

    context = {
        "editor_profiles": editor_profiles,
        "locales": locales,
        "current_user_locales": current_user_locales,
    }

    return render(request, "site_admin.html", context)