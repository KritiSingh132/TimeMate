from django import forms
from django.contrib.auth.models import User
from .models import Task, Reminder
from datetime import date, time


class TaskForm(forms.ModelForm):
    date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}),
        initial=date.today()
    )
    start_time = forms.TimeField(
        widget=forms.TimeInput(attrs={'type': 'time'}),
        initial=time(9, 0)  # 9:00 AM
    )
    end_time = forms.TimeField(
        widget=forms.TimeInput(attrs={'type': 'time'}),
        initial=time(10, 0)  # 10:00 AM
    )
    
    class Meta:
        model = Task
        fields = ['title', 'description', 'date', 'start_time', 'end_time', 'priority']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter task title'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Enter task description'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if self.user:
            # Set user field if provided
            self.fields['user'] = forms.ModelChoiceField(
                queryset=User.objects.filter(id=self.user.id),
                initial=self.user,
                widget=forms.HiddenInput()
            )
    
    def clean(self):
        cleaned_data = super().clean()
        start_time = cleaned_data.get('start_time')
        end_time = cleaned_data.get('end_time')
        date = cleaned_data.get('date')
        
        if start_time and end_time and start_time >= end_time:
            raise forms.ValidationError("End time must be after start time.")
        
        if date and date < date.today():
            raise forms.ValidationError("Task date cannot be in the past.")
        
        return cleaned_data


class TaskEditForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ['title', 'description', 'date', 'start_time', 'end_time', 'priority', 'status']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'start_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }


class ReminderForm(forms.ModelForm):
    class Meta:
        model = Reminder
        fields = ['reminder_time']
        widgets = {
            'reminder_time': forms.Select(attrs={'class': 'form-select'}),
        }


class TaskFilterForm(forms.Form):
    STATUS_CHOICES = [('', 'All Statuses')] + Task.STATUS_CHOICES
    PRIORITY_CHOICES = [('', 'All Priorities')] + Task.PRIORITY_CHOICES
    
    status = forms.ChoiceField(
        choices=STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    priority = forms.ChoiceField(
        choices=PRIORITY_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Search tasks...'})
    )


class QuickTaskForm(forms.Form):
    title = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Quick task title'})
    )
    date = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        initial=date.today()
    )
    start_time = forms.TimeField(
        widget=forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
        initial=time(9, 0)
    )
    duration = forms.IntegerField(
        min_value=15,
        max_value=480,  # 8 hours
        initial=60,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Duration (minutes)'})
    )
    priority = forms.ChoiceField(
        choices=Task.PRIORITY_CHOICES,
        initial='medium',
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    def clean(self):
        cleaned_data = super().clean()
        start_time = cleaned_data.get('start_time')
        duration = cleaned_data.get('duration')
        
        if start_time and duration:
            # Calculate end time
            start_minutes = start_time.hour * 60 + start_time.minute
            end_minutes = start_minutes + duration
            
            if end_minutes > 24 * 60:  # More than 24 hours
                raise forms.ValidationError("Task duration cannot exceed 24 hours.")
            
            # Convert back to time
            end_hour = end_minutes // 60
            end_minute = end_minutes % 60
            cleaned_data['end_time'] = time(end_hour, end_minute)
        
        return cleaned_data
