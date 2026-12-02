from .models import UserProfile

def user_preferences(request):
    if request.user.is_authenticated:
        profile, _ = UserProfile.objects.get_or_create(user=request.user, defaults={"email": request.user.email})
        return {"active_theme": profile.theme}
    return {"active_theme": "ocean"}
