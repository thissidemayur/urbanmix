"""URL configuration for the building app."""
from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('accounts/signup/', views.signup, name='signup'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('api/summary/', views.summary_json, name='summary_json'),
    path('floors/', views.floor_list, name='floor_list'),
    path('floors/<str:code>/', views.floor_detail, name='floor_detail'),
    path('spaces/add/', views.space_edit, name='space_add'),
    path('spaces/<int:pk>/edit/', views.space_edit, name='space_edit'),
    path('parking/', views.parking, name='parking'),
    path('parking/charger/<int:pk>/status/', views.charger_status, name='charger_status'),
]
