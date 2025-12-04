from django.contrib import admin
from django.contrib.sessions.models import Session
from .models import CustomUser

admin.site.register(CustomUser)
