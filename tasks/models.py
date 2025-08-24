from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.exceptions import ValidationError
from datetime import datetime, timedelta


class Task(models.Model):
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tasks')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['date', 'start_time']
        unique_together = ['user', 'date', 'start_time', 'end_time']
    
    def __str__(self):
        return f"{self.title} - {self.user.username} ({self.date})"
    
    def clean(self):
        if self.start_time and self.end_time:
            if self.start_time >= self.end_time:
                raise ValidationError("End time must be after start time.")
        
        # Check for overlapping tasks on the same day
        if self.pk:  # If updating existing task
            overlapping_tasks = Task.objects.filter(
                user=self.user,
                date=self.date,
                status__in=['pending', 'in_progress']
            ).exclude(pk=self.pk)
        else:  # If creating new task
            overlapping_tasks = Task.objects.filter(
                user=self.user,
                date=self.date,
                status__in=['pending', 'in_progress']
            )
        
        for task in overlapping_tasks:
            if (self.start_time < task.end_time and self.end_time > task.start_time):
                raise ValidationError(f"Task overlaps with '{task.title}'")
    
    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)
    
    @property
    def duration(self):
        """Calculate task duration in minutes"""
        if self.start_time and self.end_time:
            start_dt = datetime.combine(self.date, self.start_time)
            end_dt = datetime.combine(self.date, self.end_time)
            return int((end_dt - start_dt).total_seconds() / 60)
        return 0
    
    @property
    def is_overdue(self):
        """Check if task is overdue"""
        if self.status == 'completed':
            return False
        now = timezone.now()
        task_datetime = datetime.combine(self.date, self.end_time)
        task_datetime = timezone.make_aware(task_datetime)
        return now > task_datetime
    
    def mark_completed(self):
        """Mark task as completed"""
        self.status = 'completed'
        self.completed_at = timezone.now()
        self.save()
    
    def get_free_time_slots(self, date):
        """Get free time slots for a given date"""
        tasks = Task.objects.filter(
            user=self.user,
            date=date,
            status__in=['pending', 'in_progress']
        ).order_by('start_time')
        
        free_slots = []
        current_time = datetime.strptime('00:00', '%H:%M').time()
        
        for task in tasks:
            if current_time < task.start_time:
                free_slots.append({
                    'start': current_time,
                    'end': task.start_time,
                    'duration': self._calculate_duration(current_time, task.start_time)
                })
            current_time = task.end_time
        
        # Add remaining time until end of day
        end_of_day = datetime.strptime('23:59', '%H:%M').time()
        if current_time < end_of_day:
            free_slots.append({
                'start': current_time,
                'end': end_of_day,
                'duration': self._calculate_duration(current_time, end_of_day)
            })
        
        return free_slots
    
    def _calculate_duration(self, start_time, end_time):
        """Calculate duration between two times in minutes"""
        start_dt = datetime.combine(datetime.today(), start_time)
        end_dt = datetime.combine(datetime.today(), end_time)
        return int((end_dt - start_dt).total_seconds() / 60)


class Reminder(models.Model):
    REMINDER_CHOICES = [
        (10, '10 minutes before'),
        (30, '30 minutes before'),
        (60, '1 hour before'),
        (1440, '1 day before'),
    ]
    
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='reminders')
    reminder_time = models.IntegerField(choices=REMINDER_CHOICES, default=30)
    sent = models.BooleanField(default=False)
    sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['task', 'reminder_time']
    
    def __str__(self):
        return f"Reminder for {self.task.title} - {self.reminder_time} minutes before"
    
    @property
    def reminder_datetime(self):
        """Calculate when the reminder should be sent"""
        task_datetime = datetime.combine(self.task.date, self.task.start_time)
        reminder_dt = task_datetime - timedelta(minutes=self.reminder_time)
        return timezone.make_aware(reminder_dt)
    
    def should_send_reminder(self):
        """Check if reminder should be sent now"""
        if self.sent:
            return False
        
        now = timezone.now()
        return now >= self.reminder_datetime
    
    def mark_sent(self):
        """Mark reminder as sent"""
        self.sent = True
        self.sent_at = timezone.now()
        self.save()
