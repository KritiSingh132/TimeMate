from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponseRedirect
from django.urls import reverse
from django.core.paginator import Paginator
from django.db.models import Q
from django.utils import timezone
from datetime import datetime, date, timedelta
from .models import Task, Reminder
from .forms import TaskForm, TaskEditForm, ReminderForm, TaskFilterForm, QuickTaskForm


@login_required
def task_list(request):
    """Display list of tasks with filtering and pagination"""
    tasks = Task.objects.filter(user=request.user)
    
    # Apply filters
    filter_form = TaskFilterForm(request.GET)
    if filter_form.is_valid():
        status = filter_form.cleaned_data.get('status')
        priority = filter_form.cleaned_data.get('priority')
        date_from = filter_form.cleaned_data.get('date_from')
        date_to = filter_form.cleaned_data.get('date_to')
        search = filter_form.cleaned_data.get('search')
        
        if status:
            tasks = tasks.filter(status=status)
        if priority:
            tasks = tasks.filter(priority=priority)
        if date_from:
            tasks = tasks.filter(date__gte=date_from)
        if date_to:
            tasks = tasks.filter(date__lte=date_to)
        if search:
            tasks = tasks.filter(
                Q(title__icontains=search) | Q(description__icontains=search)
            )
    
    # Pagination
    paginator = Paginator(tasks, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'filter_form': filter_form,
        'total_tasks': tasks.count(),
        'completed_tasks': tasks.filter(status='completed').count(),
        'pending_tasks': tasks.filter(status='pending').count(),
    }
    return render(request, 'tasks/task_list.html', context)


@login_required
def task_detail(request, task_id):
    """Display detailed view of a task"""
    task = get_object_or_404(Task, id=task_id, user=request.user)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'complete':
            task.mark_completed()
            messages.success(request, f'Task "{task.title}" marked as completed!')
            return redirect('tasks:task_list')
        elif action == 'delete':
            task.delete()
            messages.success(request, f'Task "{task.title}" deleted successfully!')
            return redirect('tasks:task_list')
    
    context = {
        'task': task,
        'reminders': task.reminders.all(),
    }
    return render(request, 'tasks/task_detail.html', context)


@login_required
def task_create(request):
    """Create a new task"""
    if request.method == 'POST':
        form = TaskForm(request.POST, user=request.user)
        if form.is_valid():
            task = form.save(commit=False)
            task.user = request.user
            task.save()
            
            # Create default reminder
            Reminder.objects.create(task=task)
            
            messages.success(request, f'Task "{task.title}" created successfully!')
            return redirect('tasks:task_detail', task_id=task.id)
    else:
        form = TaskForm(user=request.user)
    
    context = {
        'form': form,
        'title': 'Create New Task',
    }
    return render(request, 'tasks/task_form.html', context)


@login_required
def task_edit(request, task_id):
    """Edit an existing task"""
    task = get_object_or_404(Task, id=task_id, user=request.user)
    
    if request.method == 'POST':
        form = TaskEditForm(request.POST, instance=task)
        if form.is_valid():
            form.save()
            messages.success(request, f'Task "{task.title}" updated successfully!')
            return redirect('tasks:task_detail', task_id=task.id)
    else:
        form = TaskEditForm(instance=task)
    
    context = {
        'form': form,
        'task': task,
        'title': 'Edit Task',
    }
    return render(request, 'tasks/task_form.html', context)


@login_required
def task_delete(request, task_id):
    """Delete a task"""
    task = get_object_or_404(Task, id=task_id, user=request.user)
    
    if request.method == 'POST':
        task_title = task.title
        task.delete()
        messages.success(request, f'Task "{task_title}" deleted successfully!')
        return redirect('tasks:task_list')
    
    context = {
        'task': task,
    }
    return render(request, 'tasks/task_confirm_delete.html', context)


@login_required
def quick_task_create(request):
    """Create a task quickly with minimal form"""
    if request.method == 'POST':
        form = QuickTaskForm(request.POST)
        if form.is_valid():
            task = Task(
                user=request.user,
                title=form.cleaned_data['title'],
                date=form.cleaned_data['date'],
                start_time=form.cleaned_data['start_time'],
                end_time=form.cleaned_data['end_time'],
                priority=form.cleaned_data['priority'],
            )
            task.save()
            
            # Create default reminder
            Reminder.objects.create(task=task)
            
            messages.success(request, f'Quick task "{task.title}" created successfully!')
            return redirect('tasks:task_list')
    else:
        form = QuickTaskForm()
    
    context = {
        'form': form,
    }
    return render(request, 'tasks/quick_task_form.html', context)


@login_required
def calendar_view(request):
    """Display calendar view of tasks"""
    # Get date range (current week by default)
    today = date.today()
    start_date = request.GET.get('start_date', today - timedelta(days=today.weekday()))
    end_date = request.GET.get('end_date', start_date + timedelta(days=6))
    
    if isinstance(start_date, str):
        start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
    if isinstance(end_date, str):
        end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
    
    # Get tasks for the date range
    tasks = Task.objects.filter(
        user=request.user,
        date__range=[start_date, end_date]
    ).order_by('date', 'start_time')
    
    # Group tasks by date
    tasks_by_date = {}
    for task in tasks:
        if task.date not in tasks_by_date:
            tasks_by_date[task.date] = []
        tasks_by_date[task.date].append(task)
    
    # Generate date range for calendar
    date_range = []
    current_date = start_date
    while current_date <= end_date:
        date_range.append(current_date)
        current_date += timedelta(days=1)
    
    context = {
        'tasks_by_date': tasks_by_date,
        'date_range': date_range,
        'start_date': start_date,
        'end_date': end_date,
        'today': today,
    }
    return render(request, 'tasks/calendar_view.html', context)


@login_required
def task_complete(request, task_id):
    """Mark a task as completed via AJAX"""
    if request.method == 'POST':
        task = get_object_or_404(Task, id=task_id, user=request.user)
        task.mark_completed()
        return JsonResponse({'status': 'success', 'message': 'Task marked as completed'})
    return JsonResponse({'status': 'error', 'message': 'Invalid request'}, status=400)


@login_required
def reminder_manage(request, task_id):
    """Manage reminders for a task"""
    task = get_object_or_404(Task, id=task_id, user=request.user)
    
    if request.method == 'POST':
        form = ReminderForm(request.POST)
        if form.is_valid():
            reminder_time = form.cleaned_data['reminder_time']
            
            # Remove existing reminder with same time
            task.reminders.filter(reminder_time=reminder_time).delete()
            
            # Create new reminder
            Reminder.objects.create(task=task, reminder_time=reminder_time)
            
            messages.success(request, 'Reminder updated successfully!')
            return redirect('tasks:task_detail', task_id=task.id)
    else:
        form = ReminderForm()
    
    context = {
        'form': form,
        'task': task,
        'reminders': task.reminders.all(),
    }
    return render(request, 'tasks/reminder_manage.html', context)


@login_required
def free_time_slots(request):
    """Get free time slots for a specific date"""
    selected_date = request.GET.get('date', date.today())
    if isinstance(selected_date, str):
        selected_date = datetime.strptime(selected_date, '%Y-%m-%d').date()
    
    # Get tasks for the date
    tasks = Task.objects.filter(
        user=request.user,
        date=selected_date,
        status__in=['pending', 'in_progress']
    ).order_by('start_time')
    
    # Calculate free time slots
    free_slots = []
    current_time = datetime.strptime('00:00', '%H:%M').time()
    
    for task in tasks:
        if current_time < task.start_time:
            free_slots.append({
                'start': current_time.strftime('%H:%M'),
                'end': task.start_time.strftime('%H:%M'),
                'duration': f"{int((datetime.combine(date.today(), task.start_time) - datetime.combine(date.today(), current_time)).total_seconds() / 60)} minutes"
            })
        current_time = task.end_time
    
    # Add remaining time until end of day
    end_of_day = datetime.strptime('23:59', '%H:%M').time()
    if current_time < end_of_day:
        free_slots.append({
            'start': current_time.strftime('%H:%M'),
            'end': end_of_day.strftime('%H:%M'),
            'duration': f"{int((datetime.combine(date.today(), end_of_day) - datetime.combine(date.today(), current_time)).total_seconds() / 60)} minutes"
        })
    
    return JsonResponse({'free_slots': free_slots, 'date': selected_date.strftime('%Y-%m-%d')})


@login_required
def reminder_delete(request, task_id, reminder_id):
    """Delete a reminder for a task"""
    task = get_object_or_404(Task, id=task_id, user=request.user)
    reminder = get_object_or_404(Reminder, id=reminder_id, task=task)
    
    if request.method == 'POST':
        reminder.delete()
        messages.success(request, 'Reminder deleted successfully!')
        return redirect('tasks:reminder_manage', task_id=task.id)
    
    return redirect('tasks:reminder_manage', task_id=task.id)
