from django.contrib import admin

from blog.models import Post
from .models import Profile




# Register your models here.
@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['user']