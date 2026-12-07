"""Context processors for the building app."""
from django.conf import settings


def project_meta(request):
    """Make project information and the user's role available to every template."""
    role = 'anonymous'
    user = getattr(request, 'user', None)
    if user is not None and user.is_authenticated:
        role = 'manager' if user.is_staff else 'viewer'

    return {
        'PROJECT_META': getattr(settings, 'PROJECT_META', {}),
        'USER_ROLE': role,
        'ALLOW_SIGNUP': getattr(settings, 'PORTAL_ALLOW_SIGNUP', True),
    }
