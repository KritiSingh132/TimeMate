from django.contrib import admin
from .models import Task, Reminder


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ['title', 'user', 'date', 'start_time', 'end_time', 'priority', 'status', 'is_overdue']
    list_filter = ['status', 'priority', 'date', 'user']
    search_fields = ['title', 'description', 'user__username', 'user__first_name', 'user__last_name']
    date_hierarchy = 'date'
    ordering = ['date', 'start_time']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'title', 'description')
        }),
        ('Schedule', {
            'fields': ('date', 'start_time', 'end_time')
        }),
        ('Status', {
            'fields': ('priority', 'status')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'completed_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ['created_at', 'updated_at', 'completed_at']
    
    def is_overdue(self, obj):
        return obj.is_overdue
    is_overdue.boolean = True
    is_overdue.short_description = 'Overdue'


@admin.register(Reminder)
class ReminderAdmin(admin.ModelAdmin):
    list_display = ['task', 'reminder_time', 'sent', 'sent_at', 'created_at']
    list_filter = ['sent', 'reminder_time', 'created_at']
    search_fields = ['task__title', 'task__user__username']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Reminder Information', {
            'fields': ('task', 'reminder_time')
        }),
        ('Status', {
            'fields': ('sent', 'sent_at')
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ['created_at', 'sent_at']
