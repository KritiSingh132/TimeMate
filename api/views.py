from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from django.utils import timezone
from datetime import datetime, date, timedelta
from django.db.models import Count, Q

from tasks.models import Task
from tasks.serializers import TaskSerializer
from accounts.models import UserProfile
from accounts.serializers import UserProfileSerializer


class TaskListAPIView(generics.ListCreateAPIView):
    """API view for listing and creating tasks"""
    serializer_class = TaskSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        queryset = Task.objects.filter(user=user)
        
        # Apply filters
        status_filter = self.request.query_params.get('status', None)
        priority_filter = self.request.query_params.get('priority', None)
        date_from = self.request.query_params.get('date_from', None)
        date_to = self.request.query_params.get('date_to', None)
        search = self.request.query_params.get('search', None)
        
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if priority_filter:
            queryset = queryset.filter(priority=priority_filter)
        if date_from:
            queryset = queryset.filter(date__gte=date_from)
        if date_to:
            queryset = queryset.filter(date__lte=date_to)
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) | Q(description__icontains=search)
            )
        
        return queryset.order_by('date', 'start_time')
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class TaskDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    """API view for retrieving, updating, and deleting a task"""
    serializer_class = TaskSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Task.objects.filter(user=self.request.user)


class TaskCompleteAPIView(APIView):
    """API view for marking a task as completed"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk):
        task = get_object_or_404(Task, pk=pk, user=request.user)
        task.mark_completed()
        serializer = TaskSerializer(task)
        return Response(serializer.data)


class UserProfileAPIView(generics.RetrieveUpdateAPIView):
    """API view for user profile"""
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]
    
    def get_object(self):
        return self.request.user.profile


class UserStatsAPIView(APIView):
    """API view for user statistics"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        today = date.today()
        
        # Basic stats
        total_tasks = Task.objects.filter(user=user).count()
        completed_tasks = Task.objects.filter(user=user, status='completed').count()
        pending_tasks = Task.objects.filter(user=user, status='pending').count()
        in_progress_tasks = Task.objects.filter(user=user, status='in_progress').count()
        
        # Today's tasks
        today_tasks = Task.objects.filter(user=user, date=today).count()
        today_completed = Task.objects.filter(user=user, date=today, status='completed').count()
        
        # Overdue tasks
        overdue_tasks = Task.objects.filter(
            user=user,
            date__lt=today,
            status__in=['pending', 'in_progress']
        ).count()
        
        # Completion rate
        completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
        
        # Priority distribution
        priority_stats = Task.objects.filter(user=user).values('priority').annotate(
            count=Count('id')
        ).order_by('priority')
        
        stats = {
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'pending_tasks': pending_tasks,
            'in_progress_tasks': in_progress_tasks,
            'today_tasks': today_tasks,
            'today_completed': today_completed,
            'overdue_tasks': overdue_tasks,
            'completion_rate': round(completion_rate, 1),
            'priority_stats': list(priority_stats),
        }
        
        return Response(stats)


class CalendarAPIView(APIView):
    """API view for calendar data"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        start_date = request.query_params.get('start_date', date.today())
        end_date = request.query_params.get('end_date', start_date + timedelta(days=7))
        
        if isinstance(start_date, str):
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        if isinstance(end_date, str):
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        
        tasks = Task.objects.filter(
            user=user,
            date__range=[start_date, end_date]
        ).order_by('date', 'start_time')
        
        # Group tasks by date
        tasks_by_date = {}
        for task in tasks:
            date_str = task.date.strftime('%Y-%m-%d')
            if date_str not in tasks_by_date:
                tasks_by_date[date_str] = []
            tasks_by_date[date_str].append(TaskSerializer(task).data)
        
        return Response({
            'start_date': start_date.strftime('%Y-%m-%d'),
            'end_date': end_date.strftime('%Y-%m-%d'),
            'tasks_by_date': tasks_by_date,
        })


class CalendarDateAPIView(APIView):
    """API view for calendar data for a specific date"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, date_str):
        user = request.user
        try:
            target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            return Response(
                {'error': 'Invalid date format. Use YYYY-MM-DD.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        tasks = Task.objects.filter(
            user=user,
            date=target_date
        ).order_by('start_time')
        
        # Calculate free time slots
        free_slots = []
        current_time = datetime.strptime('00:00', '%H:%M').time()
        
        for task in tasks:
            if current_time < task.start_time:
                duration_minutes = int(
                    (datetime.combine(date.today(), task.start_time) - 
                     datetime.combine(date.today(), current_time)).total_seconds() / 60
                )
                if duration_minutes >= 30:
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
        
        return Response({
            'date': date_str,
            'tasks': TaskSerializer(tasks, many=True).data,
            'free_slots': free_slots,
        })


class AnalyticsAPIView(APIView):
    """API view for analytics data"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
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
        
        # Priority distribution
        priority_distribution = Task.objects.filter(
            user=user,
            date__range=[start_date, end_date]
        ).values('priority').annotate(
            count=Count('id')
        ).order_by('priority')
        
        # Status distribution
        status_distribution = Task.objects.filter(
            user=user,
            date__range=[start_date, end_date]
        ).values('status').annotate(
            count=Count('id')
        ).order_by('status')
        
        return Response({
            'daily_completed': daily_completed,
            'priority_distribution': list(priority_distribution),
            'status_distribution': list(status_distribution),
            'start_date': start_date.strftime('%Y-%m-%d'),
            'end_date': end_date.strftime('%Y-%m-%d'),
        })


class WeeklyAnalyticsAPIView(APIView):
    """API view for weekly analytics"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        today = date.today()
        week_start = today - timedelta(days=today.weekday())
        week_end = week_start + timedelta(days=6)
        
        # Weekly task completion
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
                'date': day.strftime('%Y-%m-%d'),
                'count': count
            })
        
        # Weekly statistics
        week_tasks = Task.objects.filter(
            user=user,
            date__range=[week_start, week_end]
        )
        
        total_week_tasks = week_tasks.count()
        completed_week_tasks = week_tasks.filter(status='completed').count()
        week_completion_rate = (completed_week_tasks / total_week_tasks * 100) if total_week_tasks > 0 else 0
        
        return Response({
            'week_start': week_start.strftime('%Y-%m-%d'),
            'week_end': week_end.strftime('%Y-%m-%d'),
            'weekly_completed': weekly_completed,
            'total_week_tasks': total_week_tasks,
            'completed_week_tasks': completed_week_tasks,
            'week_completion_rate': round(week_completion_rate, 1),
        })
