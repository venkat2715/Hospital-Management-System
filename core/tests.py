from datetime import timedelta
from django.utils import timezone
from rest_framework.test import APITestCase
from .models import *

class FlowTests(APITestCase):
    def setUp(self):
        self.desk = User.objects.create_user("desk", password="x")
        self.doc_user = User.objects.create_user("doc", password="x", role="doctor")
        doctor = Doctor.objects.create(user=self.doc_user, specialization="General", fee=500)
        patient = Patient.objects.create(name="Asha", date_of_birth="1990-01-01", gender="F", phone="9000000000")
        t = (timezone.now() + timedelta(days=1)).replace(minute=0, second=0, microsecond=0)
        self.slot = {"patient": patient.id, "doctor": doctor.id, "start_time": t.isoformat()}
        self.client.force_authenticate(self.desk)

    def book(self):
        return self.client.post("/api/appointments/", self.slot)

    def test_no_double_booking_and_cancel_frees_slot(self):
        first = self.book()
        self.assertEqual(first.status_code, 201)
        self.assertEqual(self.book().status_code, 400)
        self.client.post(f"/api/appointments/{first.data['id']}/cancel/")
        self.assertEqual(self.book().status_code, 201)

    def test_consult_then_bill(self):
        a = self.book().data["id"]
        self.assertEqual(self.client.post("/api/bills/", {"appointment": a}).status_code, 400)
        self.client.force_authenticate(self.doc_user)
        r = self.client.post("/api/consultations/", {"appointment": a, "diagnosis": "Cold"})
        self.assertEqual(r.status_code, 201)
        self.client.force_authenticate(self.desk)
        bill = self.client.post("/api/bills/", {"appointment": a})
        self.assertEqual(bill.data["amount"], "500.00")

    def test_roles(self):
        self.assertEqual(self.client.get("/api/consultations/").status_code, 403)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/api/patients/").status_code, 401)

    def test_search_and_delete(self):
        pid = self.slot["patient"]
        self.book()
        self.assertEqual(self.client.get("/api/appointments/?search=9000000000").data["count"], 1)
        self.assertEqual(self.client.get("/api/patients/?search=ash").data["count"], 1)
        self.assertEqual(self.client.delete(f"/api/patients/{pid}/").status_code, 400)
        new = Patient.objects.create(name="Ravi", date_of_birth="1995-05-05", phone="9111111111", gender="M")
        self.assertEqual(self.client.delete(f"/api/patients/{new.id}/").status_code, 204)

    def test_new_modules(self):
        m = self.client.post("/api/medicines/", {"name": "Para", "stock": 1, "price": 5}).data["id"]
        self.assertEqual(self.client.post(f"/api/medicines/{m}/dispense/").status_code, 200)
        self.assertEqual(self.client.post(f"/api/medicines/{m}/dispense/").status_code, 400)
        self.assertEqual(self.client.get("/api/staff/").status_code, 403)
        self.assertEqual(self.client.get("/api/summary/").data["patients"], 1)

    def test_admin_adds_doctor(self):
        body = {"username": "drnew", "password": "Str0ng-pass-99", "specialization": "ENT", "fee": 300}
        self.assertEqual(self.client.post("/api/doctors/", body).status_code, 403)
        self.client.force_authenticate(User.objects.create_user("boss", password="x", role="admin"))
        self.assertEqual(self.client.post("/api/doctors/", body).status_code, 201)
        self.assertEqual(User.objects.get(username="drnew").role, "doctor")
