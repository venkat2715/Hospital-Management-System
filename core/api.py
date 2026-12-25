from django.db import IntegrityError, transaction
from django.db.models import ProtectedError, Q
from django.utils import timezone
from rest_framework import serializers, viewsets, mixins
from rest_framework.decorators import action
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

class Doctors(Base):
    queryset = Doctor.objects.all()
    serializer_class = make(Doctor)
    write_roles = ("admin",)

    def perform_create(self, s):
        if s.validated_data["user"].role != "doctor":
            raise serializers.ValidationError({"user": "User must have the doctor role."})
        s.save()

class Appointments(Base):
    serializer_class = AppointmentSerializer

    def get_queryset(self):
        qs = Appointment.objects.all()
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
