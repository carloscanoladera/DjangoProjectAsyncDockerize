from django.shortcuts import render, redirect
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from users.forms import (UserRegistrationForm, UserUpdateForm,
                         ProfileUpdateForm)
# Create your views here.
def register(request):

    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            # Save the new user to the database
            user = form.save()
            username = form.cleaned_data.get('username')
            messages.success(request, f'Account created for {username}! You are able to login')
            return redirect('login')
        else:
            # Surface validation errors so you can see why is_valid() is False
            # This will show errors in the Django messages (rendered in base.html)
            # and also print them to the console during development.
            errors = form.errors.as_json() if hasattr(form.errors, 'as_json') else str(form.errors)
            messages.error(request, f'Registration failed: {errors}')
            print('Registration form errors:', errors)
    else:
        form = UserRegistrationForm()

    return render(request,'users/register.html',{'form':form})

@login_required
def profile(request):

    if request.method == 'POST':
        u_form = UserUpdateForm(request.POST, instance=request.user)
        p_form = ProfileUpdateForm(request.POST,
                                   request.FILES,
                                   instance=request.user.profile)

        if u_form.is_valid() and p_form.is_valid():
            u_form.save()
            p_form.save()
            messages.success(request, f'Your account has been updated!')
            return redirect('profile')

    else:
        u_form = UserUpdateForm(instance=request.user)
        p_form = ProfileUpdateForm(instance=request.user.profile)

    context = {'u_form':u_form, 'p_form':p_form}
    return render(request, 'users/profile.html', context)