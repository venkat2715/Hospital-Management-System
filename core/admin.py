from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import *

class HmsUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Role", {"fields": ["role"]}),)

admin.site.register(User, HmsUserAdmin)
admin.site.register([Patient, Doctor, Appointment, Consultation, Bill, Medicine, LabTest, Emergency, Bed, Notification])
