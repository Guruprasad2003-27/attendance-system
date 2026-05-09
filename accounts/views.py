from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from .forms import LoginForm, UserRegistrationForm, UserUpdateForm
from .models import CustomUser
from .decorators import admin_required


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = LoginForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.get_user()
        login(request, user)
        messages.success(request, f'Welcome back, {user.get_full_name() or user.username}!')
        return redirect('dashboard')
    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('login')


@login_required
@admin_required
def manage_users(request):
    users = CustomUser.objects.all().order_by('role', 'username')
    return render(request, 'accounts/manage_users.html', {'users': users})


@login_required
@admin_required
def add_user(request):
    form = UserRegistrationForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        messages.success(request, f'User {user.username} created successfully!')
        return redirect('manage_users')
    return render(request, 'accounts/add_user.html', {'form': form, 'title': 'Add User'})


@login_required
@admin_required
def edit_user(request, pk):
    user = get_object_or_404(CustomUser, pk=pk)
    form = UserUpdateForm(request.POST or None, request.FILES or None, instance=user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'User {user.username} updated successfully!')
        return redirect('manage_users')
    return render(request, 'accounts/add_user.html', {'form': form, 'title': 'Edit User', 'user_obj': user})


@login_required
@admin_required
def delete_user(request, pk):
    user = get_object_or_404(CustomUser, pk=pk)
    if request.method == 'POST':
        username = user.username
        user.delete()
        messages.success(request, f'User {username} deleted.')
        return redirect('manage_users')
    return render(request, 'accounts/confirm_delete.html', {'user_obj': user})


@login_required
def profile_view(request):
    form = UserUpdateForm(request.POST or None, request.FILES or None, instance=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Profile updated successfully!')
        return redirect('profile')
    return render(request, 'accounts/profile.html', {'form': form})
