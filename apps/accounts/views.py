from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from rest_framework_simplejwt.tokens import RefreshToken
from .forms import UserRegistrationForm


def get_tokens_for_user(user):
    refresh = RefreshToken.for_user(user)
    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }


def login_view(request):
    # AUTH GUARD: already logged-in users skip login page
    if request.user.is_authenticated:
        return redirect('dashboard_router')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            tokens = get_tokens_for_user(user)
            response = redirect('dashboard_router')
            response.set_cookie('access_token', tokens['access'], httponly=True, samesite='Lax')
            response.set_cookie('refresh_token', tokens['refresh'], httponly=True, samesite='Lax')
            return response
        else:
            messages.error(request, 'Invalid username or password.')

    return render(request, 'accounts/login.html')


def logout_view(request):
    logout(request)
    response = redirect('landing')
    response.delete_cookie('access_token')
    response.delete_cookie('refresh_token')
    return response


def register(request):
    # AUTH GUARD: already logged-in users skip register page
    if request.user.is_authenticated:
        return redirect('dashboard_router')

    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Account created successfully! Please login.')
            return redirect('login')
    else:
        form = UserRegistrationForm()

    return render(request, 'accounts/register.html', {'form': form})
