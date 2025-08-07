from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import CreateView
from django.contrib.auth.views import LoginView
from .forms import UserRegistrationForm, UserLoginForm, UserProfileForm
from .models import User


class RegisterView(CreateView):
    """User registration view."""
    form_class = UserRegistrationForm
    template_name = 'users/register.html'
    success_url = reverse_lazy('users:login')
    
    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, 'Account created successfully! Please log in.')
        return response


class CustomLoginView(LoginView):
    """Custom login view."""
    form_class = UserLoginForm
    template_name = 'users/login.html'
    
    def get_success_url(self):
        # Redirect based on user type
        user = self.request.user
        if user.is_admin:
            return reverse_lazy('dashboard:admin_dashboard')
        else:
            return reverse_lazy('tickets:home')
    
    def form_valid(self, form):
        # Get the user before calling super().form_valid()
        user = form.get_user()
        response = super().form_valid(form)
        
        # Check if user is valid before accessing properties
        if user and user.is_authenticated:
            messages.success(self.request, f'Welcome back, {user.first_name or user.username}!')
        else:
            messages.success(self.request, 'Welcome back!')
        
        return response


@login_required
def profile_view(request):
    """User profile view."""
    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            try:
                form.save()
                messages.success(request, 'Profile updated successfully!')
                return redirect('users:profile')
            except Exception as e:
                messages.error(request, f'Error updating profile: {str(e)}')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = UserProfileForm(instance=request.user)
    
    context = {
        'form': form,
        'user': request.user
    }
    return render(request, 'users/profile.html', context)


def logout_view(request):
    """Logout view."""
    logout(request)
    messages.info(request, 'You have been logged out successfully.')
    return redirect('tickets:home')
