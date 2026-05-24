from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import logout
from django.core.mail import send_mail
from django.conf import settings
from .forms import UserRegisterForm # Imports the form from the Canvas

def register_view(request):
    """
    Handles user registration using the custom SkyWings form that includes Email.
    Sends an automatic welcome email upon successful registration.
    """
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            username = form.cleaned_data.get('username')
            email = form.cleaned_data.get('email')
            
            # 1. Send Automatic Welcome Email
            try:
                subject = 'Welcome to SkyWings Airlines'
                message = f'Hi {username},\n\nThank you for joining SkyWings! Your account has been successfully created.\n\nYou can now search for live flights, book tickets, and manage your travel dashboard directly from our platform.\n\nSafe Travels,\nThe SkyWings Team'
                email_from = settings.EMAIL_HOST_USER
                recipient_list = [email]
                
                send_mail(subject, message, email_from, recipient_list, fail_silently=True)
            except Exception as e:
                # Log error but don't stop the registration process
                print(f"Welcome email failed: {e}")

            # 2. Success message and redirect
            messages.success(request, f'Welcome to SkyWings, {username}! Your account has been created. Please log in.')
            return redirect('login')
    else:
        form = UserRegisterForm()
        
    return render(request, 'users/register.html', {'form': form})

def logout_view(request):
    """
    Logs the user out and redirects them directly to the Login page.
    """
    logout(request)
    messages.success(request, "You have been successfully logged out.")
    return redirect('login')