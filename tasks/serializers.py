from rest_framework import serializers
from .models import Task, Reminder


class ReminderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Reminder
        fields = ['id', 'reminder_time', 'sent', 'sent_at', 'created_at']


class TaskSerializer(serializers.ModelSerializer):
    reminders = ReminderSerializer(many=True, read_only=True)
    duration = serializers.ReadOnlyField()
    is_overdue = serializers.ReadOnlyField()
    
    class Meta:
        model = Task
        fields = [
            'id', 'title', 'description', 'date', 'start_time', 'end_time',
            'priority', 'status', 'created_at', 'updated_at', 'completed_at',
            'duration', 'is_overdue', 'reminders'
        ]
        read_only_fields = ['user', 'created_at', 'updated_at', 'completed_at']
    
    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        task = super().create(validated_data)
        
        # Create default reminder
        Reminder.objects.create(task=task)
        
        return task


class TaskListSerializer(serializers.ModelSerializer):
    """Simplified serializer for task lists"""
    duration = serializers.ReadOnlyField()
    is_overdue = serializers.ReadOnlyField()
    
    class Meta:
        model = Task
        fields = [
            'id', 'title', 'date', 'start_time', 'end_time',
            'priority', 'status', 'duration', 'is_overdue'
        ]


class TaskCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating tasks"""
    class Meta:
        model = Task
        fields = ['title', 'description', 'date', 'start_time', 'end_time', 'priority']
    
    def validate(self, data):
        # Check if end time is after start time
        if data['start_time'] >= data['end_time']:
            raise serializers.ValidationError("End time must be after start time.")
        
        # Check if date is not in the past
        from datetime import date
        if data['date'] < date.today():
            raise serializers.ValidationError("Task date cannot be in the past.")
        
        return data


class TaskUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating tasks"""
    class Meta:
        model = Task
        fields = ['title', 'description', 'date', 'start_time', 'end_time', 'priority', 'status']
    
    def validate(self, data):
        # Check if end time is after start time
        if 'start_time' in data and 'end_time' in data:
            if data['start_time'] >= data['end_time']:
                raise serializers.ValidationError("End time must be after start time.")
        
        return data
