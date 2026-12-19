"""Datos mínimos para probar la app antes del script de carga (#4).

    docker compose exec django python manage.py seed_demo \
        --specialist correo1@x.com --director correo2@x.com --gp correo3@x.com

Se puede correr varias veces: lo que ya existe no se duplica.
"""

from datetime import date, time, timedelta

from django.core.management.base import BaseCommand
from django.db import transaction

from core.services.patient_service import add_months
from core.models import Assignment, ClinicalFile, Doctor, Hospital, HospitalShift, Patient, Shift


def _years_ago(years, months=0, days=0):
    """Fecha de nacimiento relativa a hoy, para que las edades de prueba no caduquen."""
    return add_months(date.today(), -(12 * years + months)) - timedelta(days=days)


class Command(BaseCommand):
    help = "Crea turnos, tres hospitales, un médico por rol y pacientes de prueba."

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
        # 1er nivel integral: atiende 24 h, así hay turno noche para probar de madrugada
        center, _ = Hospital.objects.update_or_create(
            name="Centro de Salud Fátima", defaults={"level": "1_integral", "address": "Santa Cruz"}
        )
        # 1er nivel: segundo centro para elegir en la internación domiciliaria (HU-06)
        bosques, _ = Hospital.objects.get_or_create(
            name="Centro de Salud Los Bosques", defaults={"level": "1", "address": "Santa Cruz"}
        )
        for shift in (morning, afternoon):  # 1er nivel: no atiende de noche
            HospitalShift.objects.get_or_create(hospital=bosques, shift=shift)
        for hospital in (third, center):
            for shift in (morning, afternoon, night):
                HospitalShift.objects.get_or_create(hospital=hospital, shift=shift)

        people = [
            (opts["specialist"], "Especialista Demo", "1000001", "specialist", third, morning),
            (opts["director"], "Director Demo", "1000002", "director", center, morning),
            (opts["gp"], "Médico General Demo", "1000003", "general_practitioner", center, morning),
            # HU-08: más médicos generales del Centro Fátima para elegir en "Designar visita" (no inician sesión)
            ("mg.tarde@vitalia.demo", "Dra. Rosa Tarde", "1000004", "general_practitioner", center, afternoon),
            ("mg.noche@vitalia.demo", "Dr. Pablo Noche", "1000005", "general_practitioner", center, night),
        ]
        for email, name, id_card, role, hospital, shift in people:
            doctor, _ = Doctor.objects.get_or_create(email=email, defaults={"name": name, "id_card": id_card, "contact": "70000000"})
            Assignment.objects.get_or_create(
                doctor=doctor, fired_date=None,
                defaults={"hospital": hospital, "shift": shift, "role": role, "hire_date": date(2026, 1, 1)},
            )
            self.stdout.write(f"{role}: {email}")

        # Pacientes de prueba para HU-04: adultos, un menor y uno que cumple 18 hoy (R05)
        patients = [
            ("8673021", "Ana María Rojas Pérez", _years_ago(21, 5, 1), "female", "Estudiante"),
            ("8673022", "Luis Fernando Rojas Pérez", _years_ago(30, 2), "male", "Contador"),
            ("8673023", "Diego Rojas Pérez", _years_ago(16, 4), "male", "Estudiante"),
            ("4512345", "Carmen Vaca Suárez", _years_ago(78, 1, 10), "female", "Jubilada"),
            ("4512346", "Mario Suárez Vaca", _years_ago(18), "male", "Estudiante"),
        ]
        for id_card, name, birthdate, sex, occupation in patients:
            patient, created = Patient.objects.get_or_create(
                id_card=id_card,
                defaults={
                    "name": name, "birthdate": birthdate, "sex": sex, "occupation": occupation,
                    "contact": "76468337", "address": "Av. Perimetral #570, Santa Cruz",
                },
            )
            if created:
                ClinicalFile.objects.create(
                    patient=patient, admission="Datos de prueba.", clinical_history="Sin antecedentes registrados."
                )
        self.stdout.write(f"pacientes de prueba: {', '.join(p[0] for p in patients)}")
        self.stdout.write(self.style.SUCCESS("Listo."))
