from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm, PasswordChangeForm
from django.contrib import messages
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView
from django.contrib.auth.models import User
from .models import UserProfile
from .forms import UserRegistrationForm, UserProfileForm


class CustomLoginView(LoginView):
    """Custom login view with better styling"""
    template_name = 'accounts/login.html'
    redirect_authenticated_user = True
    
    def get_success_url(self):
        return reverse_lazy('dashboard:home')


class CustomLogoutView(LogoutView):
    """Custom logout view"""
    next_page = reverse_lazy('accounts:login')


class UserRegistrationView(CreateView):
    """User registration view"""
    form_class = UserRegistrationForm
    template_name = 'accounts/register.html'
    success_url = reverse_lazy('dashboard:home')
    
    def form_valid(self, form):
        response = super().form_valid(form)
        # Log the user in after successful registration
        username = form.cleaned_data.get('username')
        password = form.cleaned_data.get('password1')
        user = authenticate(username=username, password=password)
        if user:
            login(self.request, user)
            messages.success(self.request, f'Welcome to TimeMate, {user.username}!')
        return response


@login_required
def profile_view(request):
    """Display user profile"""
    user = request.user
    profile = user.profile
    
    context = {
        'user': user,
        'profile': profile,
        'total_tasks': user.tasks.count(),
        'completed_tasks': user.tasks.filter(status='completed').count(),
        'pending_tasks': user.tasks.filter(status='pending').count(),
    }
    return render(request, 'accounts/profile.html', context)


@login_required
def profile_edit(request):
    """Edit user profile"""
    if request.method == 'POST':
        user_form = UserProfileForm(request.POST, instance=request.user)
        profile_form = UserProfileForm(request.POST, instance=request.user.profile)
        
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('accounts:profile')
    else:
        user_form = UserProfileForm(instance=request.user)
        profile_form = UserProfileForm(instance=request.user.profile)
    
    context = {
        'user_form': user_form,
        'profile_form': profile_form,
    }
    return render(request, 'accounts/profile_edit.html', context)


@login_required
def password_change(request):
    """Change user password"""
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Password changed successfully!')
            return redirect('accounts:profile')
    else:
        form = PasswordChangeForm(request.user)
    
    context = {
        'form': form,
    }
    return render(request, 'accounts/password_change.html', context)


@login_required
def notification_preferences(request):
    """Manage notification preferences"""
    profile = request.user.profile
    
    if request.method == 'POST':
        # Update notification preferences
        preferences = profile.notification_preferences.copy()
        
        # Email notifications
        preferences['email_reminders'] = request.POST.get('email_reminders') == 'on'
        preferences['email_daily_summary'] = request.POST.get('email_daily_summary') == 'on'
        preferences['email_weekly_report'] = request.POST.get('email_weekly_report') == 'on'
        
        # In-app notifications
        preferences['in_app_reminders'] = request.POST.get('in_app_reminders') == 'on'
        preferences['in_app_daily_summary'] = request.POST.get('in_app_daily_summary') == 'on'
        
        profile.notification_preferences = preferences
        profile.save()
        
        messages.success(request, 'Notification preferences updated successfully!')
        return redirect('accounts:profile')
    
    context = {
        'profile': profile,
        'preferences': profile.notification_preferences,
    }
    return render(request, 'accounts/notification_preferences.html', context)


def password_reset_done(request):
    """Password reset done page"""
    return render(request, 'accounts/password_reset_done.html')


def password_reset_confirm(request):
    """Password reset confirm page"""
    return render(request, 'accounts/password_reset_confirm.html')


def password_reset_complete(request):
    """Password reset complete page"""
    return render(request, 'accounts/password_reset_complete.html')
