from django.urls import path
from . import views
from django.shortcuts import render

urlpatterns = [
    path('', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),                
    path("dhokbabana/", views.dhokbabana_view, name="dhokbabana"),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path("logout/", views.logout_view, name="logout"),
    path("view_mess/", views.view_mess_view, name="view_mess"),
    path("leave_mess/", views.leave_mess_view, name="leave_mess"),
    path('change_mess/', views.change_mess_view, name='change_mess'),


]
