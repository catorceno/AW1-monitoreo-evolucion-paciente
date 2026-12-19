"""Datos mínimos para probar el login (HU-01) antes del script de carga (#4).

    docker compose exec django python manage.py seed_demo \
        --specialist correo1@x.com --director correo2@x.com --gp correo3@x.com
"""

from datetime import date, time

from django.core.management.base import BaseCommand
from django.db import transaction

from core.models import Assignment, Doctor, Hospital, HospitalShift, Shift


class Command(BaseCommand):
    help = "Crea turnos, dos hospitales y un médico por rol con los correos dados."

    def add_arguments(self, parser):
        parser.add_argument("--specialist", required=True)
        parser.add_argument("--director", required=True)
        parser.add_argument("--gp", required=True)

    @transaction.atomic
    def handle(self, *args, **opts):
        morning, _ = Shift.objects.get_or_create(name="morning", defaults={"start_time": time(7, 30), "end_time": time(13, 30)})
        afternoon, _ = Shift.objects.get_or_create(name="afternoon", defaults={"start_time": time(13, 30), "end_time": time(19, 30)})
        night, _ = Shift.objects.get_or_create(name="night", defaults={"start_time": time(19, 30), "end_time": time(7, 30)})

        third, _ = Hospital.objects.get_or_create(name="Hospital San Juan de Dios", defaults={"level": "3", "address": "Santa Cruz"})
        center, _ = Hospital.objects.get_or_create(name="Centro de Salud Fátima", defaults={"level": "1", "address": "Santa Cruz"})
        for shift in (morning, afternoon, night):
            HospitalShift.objects.get_or_create(hospital=third, shift=shift)
        for shift in (morning, afternoon):
            HospitalShift.objects.get_or_create(hospital=center, shift=shift)

        people = [
            (opts["specialist"], "Especialista Demo", "1000001", "specialist", third, morning),
            (opts["director"], "Director Demo", "1000002", "director", center, morning),
            (opts["gp"], "Médico General Demo", "1000003", "general_practitioner", center, morning),
        ]
        for email, name, id_card, role, hospital, shift in people:
            doctor, _ = Doctor.objects.get_or_create(email=email, defaults={"name": name, "id_card": id_card, "contact": "70000000"})
            Assignment.objects.get_or_create(
                doctor=doctor, fired_date=None,
                defaults={"hospital": hospital, "shift": shift, "role": role, "hire_date": date(2026, 1, 1)},
            )
            self.stdout.write(f"{role}: {email}")
        self.stdout.write(self.style.SUCCESS("Listo."))
