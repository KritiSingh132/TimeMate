from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from datetime import datetime, date, timedelta
from tasks.models import Task
from django.db.models import Count, Q


@login_required
def home(request):
    """Main dashboard home page"""
    user = request.user
    today = date.today()
    
    # Get today's tasks
    today_tasks = Task.objects.filter(
        user=user,
        date=today
    ).order_by('start_time')
    
    # Get upcoming tasks (next 7 days)
    upcoming_tasks = Task.objects.filter(
        user=user,
        date__gte=today,
        date__lte=today + timedelta(days=7),
        status__in=['pending', 'in_progress']
    ).order_by('date', 'start_time')[:10]
    
    # Get overdue tasks
    overdue_tasks = Task.objects.filter(
        user=user,
        date__lt=today,
        status__in=['pending', 'in_progress']
    ).order_by('date', 'start_time')[:5]
    
    # Get recent completed tasks
    recent_completed = Task.objects.filter(
        user=user,
        status='completed'
    ).order_by('-completed_at')[:5]
    
    # Calculate statistics
    total_tasks = Task.objects.filter(user=user).count()
    completed_tasks = Task.objects.filter(user=user, status='completed').count()
    pending_tasks = Task.objects.filter(user=user, status='pending').count()
    in_progress_tasks = Task.objects.filter(user=user, status='in_progress').count()
    
    # Calculate completion rate
    completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
    
    # Get tasks by priority
    priority_stats = Task.objects.filter(user=user).values('priority').annotate(
        count=Count('id')
    ).order_by('priority')
    
    # Get weekly task completion trend
    week_start = today - timedelta(days=today.weekday())
    weekly_completed = []
    for i in range(7):
        day = week_start + timedelta(days=i)
        count = Task.objects.filter(
            user=user,
            date=day,
            status='completed'
        ).count()
        weekly_completed.append({
            'day': day.strftime('%A'),
            'date': day,
            'count': count
        })
    
    context = {
        'today_tasks': today_tasks,
        'upcoming_tasks': upcoming_tasks,
        'overdue_tasks': overdue_tasks,
        'recent_completed': recent_completed,
        'total_tasks': total_tasks,
        'completed_tasks': completed_tasks,
        'pending_tasks': pending_tasks,
        'in_progress_tasks': in_progress_tasks,
        'completion_rate': round(completion_rate, 1),
        'priority_stats': priority_stats,
        'weekly_completed': weekly_completed,
        'today': today,
    }
    return render(request, 'dashboard/home.html', context)


@login_required
def analytics(request):
    """Analytics and statistics page"""
    user = request.user
    
    # Date range for analytics (last 30 days)
    end_date = date.today()
    start_date = end_date - timedelta(days=30)
    
    # Task completion trend
    daily_completed = []
    current_date = start_date
    while current_date <= end_date:
        count = Task.objects.filter(
            user=user,
            date=current_date,
            status='completed'
        ).count()
        daily_completed.append({
            'date': current_date.strftime('%Y-%m-%d'),
            'count': count
        })
        current_date += timedelta(days=1)
    
    # Tasks by priority
    priority_distribution = Task.objects.filter(
        user=user,
        date__range=[start_date, end_date]
    ).values('priority').annotate(
        count=Count('id')
    ).order_by('priority')
    
    # Tasks by status
    status_distribution = Task.objects.filter(
        user=user,
        date__range=[start_date, end_date]
    ).values('status').annotate(
        count=Count('id')
    ).order_by('status')
    
    # Most productive days
    productive_days = Task.objects.filter(
        user=user,
        status='completed',
        date__range=[start_date, end_date]
    ).values('date').annotate(
        completed_count=Count('id')
    ).order_by('-completed_count')[:7]
    
    # Average tasks per day
    total_days = (end_date - start_date).days + 1
    total_tasks_in_period = Task.objects.filter(
        user=user,
        date__range=[start_date, end_date]
    ).count()
    avg_tasks_per_day = total_tasks_in_period / total_days if total_days > 0 else 0
    
    # Completion rate by priority
    priority_completion = {}
    for priority, _ in Task.PRIORITY_CHOICES:
        total = Task.objects.filter(
            user=user,
            priority=priority,
            date__range=[start_date, end_date]
        ).count()
        completed = Task.objects.filter(
            user=user,
            priority=priority,
            status='completed',
            date__range=[start_date, end_date]
        ).count()
        completion_rate = (completed / total * 100) if total > 0 else 0
        priority_completion[priority] = {
            'total': total,
            'completed': completed,
            'rate': round(completion_rate, 1)
        }
    
    context = {
        'daily_completed': daily_completed,
        'priority_distribution': priority_distribution,
        'status_distribution': status_distribution,
        'productive_days': productive_days,
        'avg_tasks_per_day': round(avg_tasks_per_day, 1),
        'priority_completion': priority_completion,
        'start_date': start_date,
        'end_date': end_date,
    }
    return render(request, 'dashboard/analytics.html', context)


@login_required
def weekly_report(request):
    """Weekly task report"""
    user = request.user
    today = date.today()
    
    # Get current week
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)
    
    # Get tasks for the week
    week_tasks = Task.objects.filter(
        user=user,
        date__range=[week_start, week_end]
    ).order_by('date', 'start_time')
    
    # Group tasks by day
    tasks_by_day = {}
    for task in week_tasks:
        if task.date not in tasks_by_day:
            tasks_by_day[task.date] = []
        tasks_by_day[task.date].append(task)
    
    # Calculate weekly statistics
    total_week_tasks = week_tasks.count()
    completed_week_tasks = week_tasks.filter(status='completed').count()
    pending_week_tasks = week_tasks.filter(status='pending').count()
    in_progress_week_tasks = week_tasks.filter(status='in_progress').count()
    
    # Calculate completion rate for the week
    week_completion_rate = (completed_week_tasks / total_week_tasks * 100) if total_week_tasks > 0 else 0
    
    # Get tasks by priority for the week
    week_priority_stats = week_tasks.values('priority').annotate(
        count=Count('id')
    ).order_by('priority')
    
    # Generate date range for the week
    date_range = []
    current_date = week_start
    while current_date <= week_end:
        date_range.append(current_date)
        current_date += timedelta(days=1)
    
    context = {
        'week_tasks': week_tasks,
        'tasks_by_day': tasks_by_day,
        'date_range': date_range,
        'week_start': week_start,
        'week_end': week_end,
        'total_week_tasks': total_week_tasks,
        'completed_week_tasks': completed_week_tasks,
        'pending_week_tasks': pending_week_tasks,
        'in_progress_week_tasks': in_progress_week_tasks,
        'week_completion_rate': round(week_completion_rate, 1),
        'week_priority_stats': week_priority_stats,
    }
    return render(request, 'dashboard/weekly_report.html', context)


@login_required
def free_time_analysis(request):
    """Analyze free time slots"""
    user = request.user
    today = date.today()
    
    # Get date range (next 7 days)
    end_date = today + timedelta(days=7)
    
    free_time_data = []
    current_date = today
    
    while current_date <= end_date:
        # Get tasks for this date
        day_tasks = Task.objects.filter(
            user=user,
            date=current_date,
            status__in=['pending', 'in_progress']
        ).order_by('start_time')
        
        # Calculate free time slots
        free_slots = []
        current_time = datetime.strptime('00:00', '%H:%M').time()
        
        for task in day_tasks:
            if current_time < task.start_time:
                duration_minutes = int(
                    (datetime.combine(date.today(), task.start_time) - 
                     datetime.combine(date.today(), current_time)).total_seconds() / 60
                )
                if duration_minutes >= 30:  # Only show slots of 30+ minutes
                    free_slots.append({
                        'start': current_time.strftime('%H:%M'),
                        'end': task.start_time.strftime('%H:%M'),
                        'duration': duration_minutes
                    })
            current_time = task.end_time
        
        # Add remaining time until end of day
        end_of_day = datetime.strptime('23:59', '%H:%M').time()
        if current_time < end_of_day:
            duration_minutes = int(
                (datetime.combine(date.today(), end_of_day) - 
                 datetime.combine(date.today(), current_time)).total_seconds() / 60
            )
            if duration_minutes >= 30:
                free_slots.append({
                    'start': current_time.strftime('%H:%M'),
                    'end': end_of_day.strftime('%H:%M'),
                    'duration': duration_minutes
                })
        
        free_time_data.append({
            'date': current_date,
            'day_name': current_date.strftime('%A'),
            'free_slots': free_slots,
            'total_free_minutes': sum(slot['duration'] for slot in free_slots),
            'task_count': day_tasks.count()
        })
        
        current_date += timedelta(days=1)
    
    # Calculate average free time per day
    total_free_minutes = sum(day['total_free_minutes'] for day in free_time_data)
    avg_free_minutes = total_free_minutes / len(free_time_data) if free_time_data else 0
    
    context = {
        'free_time_data': free_time_data,
        'total_free_minutes': total_free_minutes,
        'avg_free_minutes': round(avg_free_minutes, 1),
        'avg_free_hours': round(avg_free_minutes / 60, 1),
        'start_date': today,
        'end_date': end_date,
    }
    return render(request, 'dashboard/free_time_analysis.html', context)
