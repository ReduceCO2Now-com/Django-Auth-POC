import json

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_http_methods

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


def auth_current_user(request):
    user = request.user

    if not user.is_authenticated:
        return JsonResponse(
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

    return JsonResponse(
        {
            "is_authenticated": True,
            "username": user.username,
            "email": user.email,
            "is_superuser": user.is_superuser,
            "is_editor": is_editor,
            "locales": locales,
        }
    )


@login_required
def editors_api(request):
    if not user_is_superuser(request.user):
        return JsonResponse(
            {"detail": "You do not have permission to access this resource."},
            status=403,
        )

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

    return JsonResponse({"locales": data})


@login_required
@require_http_methods(["POST"])
def create_editor_api(request):
    if not user_is_superuser(request.user):
        return JsonResponse(
            {"detail": "You do not have permission to access this resource."},
            status=403,
        )

    try:
        payload = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"detail": "Invalid JSON."}, status=400)

    username = payload.get("username", "").strip()
    email = payload.get("email", "").strip()
    password = payload.get("password", "")
    locale_codes = payload.get("locales", [])

    if not username:
        return JsonResponse({"detail": "Username is required."}, status=400)

    if not password:
        return JsonResponse({"detail": "Password is required."}, status=400)

    if not isinstance(locale_codes, list):
        return JsonResponse({"detail": "Locales must be a list."}, status=400)

    User = get_user_model()

    if User.objects.filter(username=username).exists():
        return JsonResponse({"detail": "A user with this username already exists."}, status=400)

    locales = list(Locale.objects.filter(code__in=locale_codes))

    found_locale_codes = {locale.code for locale in locales}
    missing_locale_codes = sorted(set(locale_codes) - found_locale_codes)

    if missing_locale_codes:
        return JsonResponse(
            {
                "detail": "One or more locales do not exist.",
                "missing_locales": missing_locale_codes,
            },
            status=400,
        )

    user = User.objects.create_user(
        username=username,
        email=email,
        password=password,
    )

    editor_profile = EditorProfile.objects.create(user=user)
    editor_profile.locales.set(locales)

    return JsonResponse(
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
        status=201,
    )


@login_required
@require_http_methods(["DELETE"])
def delete_editor_api(request, profile_id):
    if not user_is_superuser(request.user):
        return JsonResponse(
            {"detail": "You do not have permission to access this resource."},
            status=403,
        )

    editor_profile = get_object_or_404(EditorProfile, id=profile_id)
    user = editor_profile.user

    username = user.username

    editor_profile.delete()
    user.delete()

    return JsonResponse(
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
