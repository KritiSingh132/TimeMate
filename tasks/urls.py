from django.urls import path
from . import views

app_name = 'tasks'

urlpatterns = [
    # Task management
    path('', views.task_list, name='task_list'),
    path('create/', views.task_create, name='task_create'),
    path('quick-create/', views.quick_task_create, name='quick_task_create'),
    path('<int:task_id>/', views.task_detail, name='task_detail'),
    path('<int:task_id>/edit/', views.task_edit, name='task_edit'),
    path('<int:task_id>/delete/', views.task_delete, name='task_delete'),
    path('<int:task_id>/complete/', views.task_complete, name='task_complete'),
    
    # Calendar and views
    path('calendar/', views.calendar_view, name='calendar_view'),
    
    # Reminders
    path('<int:task_id>/reminders/', views.reminder_manage, name='reminder_manage'),
    path('<int:task_id>/reminders/<int:reminder_id>/delete/', views.reminder_delete, name='reminder_delete'),
    
    # API endpoints
    path('api/free-time-slots/', views.free_time_slots, name='free_time_slots'),
]
