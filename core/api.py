from django.contrib.auth.password_validation import validate_password
from django.db import IntegrityError, transaction
from django.db.models import F, ProtectedError, Q, Sum
from django.utils import timezone
from rest_framework import serializers, viewsets, mixins
from rest_framework.decorators import action, api_view
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from .models import *

def allow(*roles):
    class HasRole(BasePermission):
        def has_permission(self, request, view):
            return request.user.is_authenticated and request.user.role in roles
    return [HasRole]

FRONT = ("admin", "receptionist")
ALL = FRONT + ("doctor",)

def make(m, read_only=()):
    meta = type("Meta", (), {"model": m, "fields": "__all__", "read_only_fields": read_only})
    return type(m.__name__ + "Serializer", (serializers.ModelSerializer,), {"Meta": meta})

class AppointmentSerializer(make(Appointment, ("status",))):
    patient_name = serializers.CharField(source="patient.name", read_only=True)
    doctor_name = serializers.CharField(source="doctor.user.username", read_only=True)

    def validate_start_time(self, t):
        if t <= timezone.now():
            raise serializers.ValidationError("Choose a future time.")
        if t.minute not in (0, 30) or t.second or t.microsecond:
            raise serializers.ValidationError("Slots start on the hour or half hour.")
        return t

# Only patients with no appointments can be deleted.
class Base(mixins.CreateModelMixin, mixins.ListModelMixin,
           mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    read_roles, write_roles = ALL, FRONT

    def get_permissions(self):
        roles = self.read_roles if self.action in ("list", "retrieve") else self.write_roles
        return [p() for p in allow(*roles)]

class Patients(mixins.UpdateModelMixin, mixins.DestroyModelMixin, Base):
    serializer_class = make(Patient)

    def get_queryset(self):
        qs = Patient.objects.all()
        if self.request.user.role == "doctor":
            qs = qs.filter(appointment__doctor__user=self.request.user).distinct()
        q = self.request.query_params.get("search")
        return qs.filter(Q(name__istartswith=q) | Q(phone=q)) if q else qs

    def perform_destroy(self, patient):
        try:
            patient.delete()
        except ProtectedError:
            raise serializers.ValidationError("Patient has appointments, so the record is kept.")

class DoctorSerializer(make(Doctor)):
    name = serializers.CharField(source="user.username", read_only=True)

@api_view(["GET"])
def me(request):
    return Response({"username": request.user.username, "role": request.user.role})

class Doctors(Base):
    queryset = Doctor.objects.all()
    serializer_class = DoctorSerializer
    write_roles = ("admin",)

    def get_serializer_class(self):
        return NewDoctor if self.action == "create" else DoctorSerializer

class Appointments(Base):
    serializer_class = AppointmentSerializer

    def get_queryset(self):
        qs = Appointment.objects.select_related("patient", "doctor__user")
        if self.request.user.role == "doctor":
            qs = qs.filter(doctor__user=self.request.user)
        q = self.request.query_params.get("search")
        if q:
            qs = qs.filter(Q(patient__name__istartswith=q) | Q(patient__phone=q))
        return qs

    def perform_create(self, s):
        try:
            with transaction.atomic():
                s.save()
        except IntegrityError:
            raise serializers.ValidationError({"start_time": "That slot is already booked."})

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        changed = Appointment.objects.filter(pk=self.get_object().pk, status="booked").update(status="cancelled")
        if not changed:
            raise serializers.ValidationError("Only booked appointments can be cancelled.")
        return Response({"status": "cancelled"})

class Consultations(Base):
    serializer_class = make(Consultation)
    read_roles = write_roles = ("doctor",)

    def get_queryset(self):
        return Consultation.objects.filter(appointment__doctor__user=self.request.user).order_by("id")

    @transaction.atomic
    def perform_create(self, s):
        a = Appointment.objects.select_for_update().get(pk=s.validated_data["appointment"].pk)
        if a.doctor.user_id != self.request.user.id or a.status != "booked":
            raise serializers.ValidationError("Not your booked appointment.")
        s.save()
        a.status = "completed"
        a.save(update_fields=["status"])

class Bills(Base):
    queryset = Bill.objects.order_by("id")
    serializer_class = make(Bill, ("amount", "paid"))
    read_roles = FRONT

    def perform_create(self, s):
        a = s.validated_data["appointment"]
        if a.status != "completed":
            raise serializers.ValidationError("Bill only completed appointments.")
        s.save(amount=a.doctor.fee)

    @action(detail=True, methods=["post"])
    def pay(self, request, pk=None):
        if not Bill.objects.filter(pk=self.get_object().pk, paid=False).update(paid=True):
            raise serializers.ValidationError("Already paid.")
        return Response({"paid": True})

def crud(model, read=ALL, write=FRONT, extra=()):
    return type(model.__name__ + "s", (mixins.UpdateModelMixin, Base, *extra), {
        "queryset": model.objects.order_by("-id"), "serializer_class": make(model),
        "read_roles": read, "write_roles": write})

class Dispense:
    @action(detail=True, methods=["post"])
    def dispense(self, request, pk=None):
        item = self.get_object()
        if not Medicine.objects.filter(pk=item.pk, stock__gt=0).update(stock=F("stock") - 1):
            raise serializers.ValidationError("Out of stock.")
        return Response({"ok": True})

Medicines = crud(Medicine, extra=(Dispense,))
Emergencies = crud(Emergency)
Beds = crud(Bed)
Notifications = crud(Notification, write=("admin",))

class LabTests(crud(LabTest, write=ALL)):
    def get_queryset(self):
        qs = LabTest.objects.order_by("-id")
        if self.request.user.role == "doctor":
            qs = qs.filter(patient__appointment__doctor__user=self.request.user).distinct()
        return qs

    def perform_create(self, s):
        user = self.request.user
        if user.role == "doctor" and not Appointment.objects.filter(patient=s.validated_data["patient"], doctor__user=user).exists():
            raise serializers.ValidationError("Not your patient.")
        s.save()

class Staff(viewsets.ReadOnlyModelViewSet):
    queryset = User.objects.order_by("id")
    serializer_class = type("StaffSerializer", (serializers.ModelSerializer,), {
        "Meta": type("Meta", (), {"model": User, "fields": ["id", "username", "role", "is_active"]})})

    def get_permissions(self):
        return [p() for p in allow("admin")]

@api_view(["GET"])
def summary(request):
    data = {
        "patients": Patient.objects.count(),
        "doctors": Doctor.objects.count(),
        "booked_appointments": Appointment.objects.filter(status="booked").count(),
        "free_beds": Bed.objects.filter(patient=None).count(),
        "open_emergencies": Emergency.objects.filter(resolved=False).count(),
        "low_stock_medicines": Medicine.objects.filter(stock__lt=10).count(),
    }
    if request.user.role in FRONT:
        data["revenue_collected"] = Bill.objects.filter(paid=True).aggregate(t=Sum("amount"))["t"] or 0
        data["unpaid_bills"] = Bill.objects.filter(paid=False).count()
    return Response(data)

class NewDoctor(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True)
    specialization = serializers.CharField(max_length=100)
    fee = serializers.DecimalField(max_digits=8, decimal_places=2, min_value=0)

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("Username already taken.")
        return value

    def validate_password(self, value):
        validate_password(value)
        return value

    @transaction.atomic
    def create(self, data):
        user = User.objects.create_user(data["username"], password=data["password"], role="doctor")
        return Doctor.objects.create(user=user, specialization=data["specialization"], fee=data["fee"])

    def to_representation(self, doctor):
        return DoctorSerializer(doctor).data
