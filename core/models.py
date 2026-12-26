from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models import Q

class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin"
        DOCTOR = "doctor"
        RECEPTIONIST = "receptionist"
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.RECEPTIONIST)

class Patient(models.Model):
    name = models.CharField(max_length=100, db_index=True)
    date_of_birth = models.DateField()
    gender = models.CharField(max_length=10)
    phone = models.CharField(max_length=15, unique=True)
    medical_history = models.TextField(blank=True, default="")
    medicines = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["id"]

class Doctor(models.Model):
    user = models.OneToOneField(User, on_delete=models.PROTECT)
    specialization = models.CharField(max_length=100)
    fee = models.DecimalField(max_digits=8, decimal_places=2)

    class Meta:
        ordering = ["id"]

class Appointment(models.Model):
    class Status(models.TextChoices):
        BOOKED = "booked"
        COMPLETED = "completed"
        CANCELLED = "cancelled"
    patient = models.ForeignKey(Patient, on_delete=models.PROTECT)
    doctor = models.ForeignKey(Doctor, on_delete=models.PROTECT)
    start_time = models.DateTimeField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.BOOKED)

    class Meta:
        ordering = ["start_time", "id"]
        constraints = [models.UniqueConstraint(fields=["doctor", "start_time"],
            condition=~Q(status="cancelled"), name="unique_active_slot")]

class Consultation(models.Model):
    appointment = models.OneToOneField(Appointment, on_delete=models.PROTECT)
    diagnosis = models.TextField()
    prescription = models.TextField(blank=True)

class Bill(models.Model):
    appointment = models.OneToOneField(Appointment, on_delete=models.PROTECT)
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    paid = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

class Medicine(models.Model):
    name = models.CharField(max_length=100, unique=True)
    stock = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=8, decimal_places=2)

class LabTest(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.PROTECT)
    test_name = models.CharField(max_length=100)
    result = models.TextField(blank=True, default="")

class Emergency(models.Model):
    patient_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15, blank=True, default="")
    severity = models.CharField(max_length=10, choices=[(s, s) for s in ("critical", "serious", "stable")])
    condition = models.TextField()
    resolved = models.BooleanField(default=False)

class Bed(models.Model):
    ward = models.CharField(max_length=50)
    number = models.PositiveIntegerField()
    patient = models.OneToOneField(Patient, null=True, blank=True, on_delete=models.PROTECT)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["ward", "number"], name="unique_bed")]

class Notification(models.Model):
    message = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)
