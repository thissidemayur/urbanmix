"""Root URL configuration for the urbanmix project."""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from building.forms import PortalAuthenticationForm

urlpatterns = [
    path('admin/', admin.site.urls),
    # Our own login route comes first so it can use the portal form and skip the
    # login page for people who are already signed in.
    path('accounts/login/', auth_views.LoginView.as_view(
        authentication_form=PortalAuthenticationForm,
        redirect_authenticated_user=True,
    ), name='login'),
    # logout, password change, ... (logout is POST-only in current Django)
    path('accounts/', include('django.contrib.auth.urls')),
    path('', include('building.urls')),
]
