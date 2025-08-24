from django.urls import path
from . import views

app_name = 'api'

urlpatterns = [
    # Task API endpoints
    path('tasks/', views.TaskListAPIView.as_view(), name='task-list'),
    path('tasks/<int:pk>/', views.TaskDetailAPIView.as_view(), name='task-detail'),
    path('tasks/<int:pk>/complete/', views.TaskCompleteAPIView.as_view(), name='task-complete'),
    
    # User API endpoints
    path('user/profile/', views.UserProfileAPIView.as_view(), name='user-profile'),
    path('user/stats/', views.UserStatsAPIView.as_view(), name='user-stats'),
    
    # Calendar API endpoints
    path('calendar/', views.CalendarAPIView.as_view(), name='calendar'),
    path('calendar/<str:date>/', views.CalendarDateAPIView.as_view(), name='calendar-date'),
    
    # Analytics API endpoints
    path('analytics/', views.AnalyticsAPIView.as_view(), name='analytics'),
    path('analytics/weekly/', views.WeeklyAnalyticsAPIView.as_view(), name='weekly-analytics'),
]
