from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.home, name='home'),
    path('analytics/', views.analytics, name='analytics'),
    path('weekly-report/', views.weekly_report, name='weekly_report'),
    path('free-time-analysis/', views.free_time_analysis, name='free_time_analysis'),
]
