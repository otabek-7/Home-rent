from __future__ import annotations

from django.contrib.auth import get_user_model

from .views import _lang, _texts
from .models import Profile

User = get_user_model()


def common(request):
    """
    Provide language-aware context so shared templates (incl. auth) get translations.
    """
    lang = _lang(request)
    avatar_url = ""
    user = getattr(request, "user", None)
    if user and getattr(user, "is_authenticated", False):
        try:
            profile = Profile.objects.select_related("user").filter(user=user).first()
            if profile and profile.avatar:
                avatar_url = profile.avatar.url
        except Exception:
            avatar_url = ""
    return {
        "lang": lang,
        "lang_query": f"?lang={lang}",
        "path": request.path,
        "t": _texts(lang),
        "user_avatar_url": avatar_url,
    }
