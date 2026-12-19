"""Cambia el turno de la asignación activa de un médico (para probar R01 a cualquier hora).

    docker compose exec django python manage.py set_shift --email correo@x.com --shift night
"""

from django.core.management.base import BaseCommand, CommandError

from core.models import Assignment, HospitalShift, Shift


class Command(BaseCommand):
    help = "Cambia el turno (morning, afternoon, night) de la asignación activa de un médico."

    def add_arguments(self, parser):
        parser.add_argument("--email", required=True)
        parser.add_argument("--shift", required=True, choices=["morning", "afternoon", "night"])

    def handle(self, *args, **opts):
        assignment = Assignment.objects.filter(doctor__email__iexact=opts["email"], fired_date__isnull=True).first()
        if assignment is None:
            raise CommandError("Ese correo no tiene una asignación activa.")
        shift = Shift.objects.get(name=opts["shift"])
        if not HospitalShift.objects.filter(hospital=assignment.hospital, shift=shift).exists():
            raise CommandError(f"{assignment.hospital.name} no tiene turno {shift.name}.")
        assignment.shift = shift
        assignment.save(update_fields=["shift"])
        start, end = shift.start_time.strftime("%H:%M"), shift.end_time.strftime("%H:%M")
        self.stdout.write(self.style.SUCCESS(f"{opts['email']}: turno {shift.name} ({start} a {end})."))
