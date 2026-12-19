"""Carga masiva reproducible (#4): 100 000 filas por tabla transaccional, respetando las reglas.

    docker compose exec django python manage.py seed_bulk            # 100 000
    docker compose exec django python manage.py seed_bulk --size 2000

- Los valores salen de fórmulas sobre el número de fila (sin azar): dos corridas sobre una
  base vacía dan exactamente los mismos datos y los mismos conteos.
- Si la carga ya está hecha, no hace nada (se puede correr dos veces sin duplicar).
- Las filas se generan dentro de PostgreSQL con generate_series: no pasan por Python, por eso
  1,2 millones de mediciones entran en segundos.
- Convive con seed_demo: reutiliza sus hospitales por nombre y usa otros rangos de CI.
"""

from datetime import time

from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from core.models import Doctor, Hospital, HospitalShift, HospitalSpecialty, Shift, Specialty

BULK_EMAIL = "@bulk.vitalia"
PATIENT_CI = 10_000_000  # CI de pacientes: 10000001, 10000002, ... (8 dígitos)
DOCTOR_CI = 20_000_000

SPECIALTIES = [
    "Medicina interna", "Cardiología", "Neumología", "Gastroenterología", "Nefrología", "Neurología",
    "Endocrinología", "Infectología", "Oncología", "Traumatología", "Geriatría", "Cirugía general",
    "Urología", "Reumatología", "Hematología",
]
# (nombre, nivel). Los tres primeros coinciden con seed_demo para que se reutilicen.
HOSPITALS = [("Hospital San Juan de Dios", "3"), ("Centro de Salud Fátima", "1_integral"), ("Centro de Salud Los Bosques", "1")]
HOSPITALS += [(f"Hospital {name}", level) for name, level in [
    ("Japonés", "3"), ("de Niños Mario Ortiz", "3"), ("Obrero", "3"), ("Francés", "2"), ("Villa 1ro de Mayo", "2"),
    ("Pampa de la Isla", "2"), ("Plan 3000", "2"), ("El Bajío", "2"), ("La Villa", "2"),
]]
HOSPITALS += [(f"Centro de Salud {name}", "1_integral" if i % 2 else "1") for i, name in enumerate([
    "El Torno", "Los Lotes", "Satélite Norte", "Urubó", "Villa Primero de Mayo", "Palmasola", "Barrio Lindo",
    "Las Pampitas", "San Aurelio", "El Quior", "Cotoca", "Warnes", "Paurito", "La Guardia", "Montero Hoyos",
    "Santa Rosita", "Antofagasta", "Pedro Diez", "Los Chacos", "Nuevo Palmar", "Primavera", "San Antonio",
    "Toborochi", "Mapaizo", "Guaracachi", "Bolívar", "Pampa Guaraní",
])]

FIRST_NAMES = ["Ana", "Luis", "María", "Carlos", "Lucía", "Jorge", "Sofía", "Diego", "Valeria", "Miguel",
               "Camila", "Andrés", "Paola", "Fernando", "Daniela", "Ricardo", "Gabriela", "Raúl", "Natalia", "Óscar"]
LAST_NAMES = ["Rojas", "Pérez", "Gutiérrez", "Vargas", "Mamani", "Flores", "Suárez", "Justiniano", "Montaño", "Áñez",
              "Rodríguez", "Quispe", "Salvatierra", "Paz", "Cuéllar", "Moreno", "Chávez", "Ribera", "Soliz", "Arteaga"]
OCCUPATIONS = ["Estudiante", "Comerciante", "Docente", "Contador", "Albañil", "Enfermera", "Chofer", "Jubilado",
               "Agricultor", "Ingeniera", "Ama de casa", "Mecánico"]
STREETS = ["Av. Banzer", "Av. Busch", "Av. Grigotá", "Av. Santos Dumont", "Av. Piraí", "Av. Alemana", "Av. Mutualista",
           "Av. Paraguá", "Av. Virgen de Cotoca", "Av. Beni"]


def _array(values):
    return "ARRAY[" + ",".join("'" + v.replace("'", "''") + "'" for v in values) + "]"


NAME = (
    f"({_array(FIRST_NAMES)})[1 + n % {len(FIRST_NAMES)}] || ' ' || "
    f"({_array(LAST_NAMES)})[1 + (n / {len(FIRST_NAMES)}) % {len(LAST_NAMES)}] || ' ' || "
    f"({_array(LAST_NAMES)})[1 + (n / 7) % {len(LAST_NAMES)}]"
)


class Command(BaseCommand):
    help = "Carga 100 000 filas coherentes por tabla transaccional (reproducible)."

    def add_arguments(self, parser):
        parser.add_argument("--size", type=int, default=100_000, help="Filas por tabla (por defecto 100 000).")

    def handle(self, *args, size, **opts):
        if size < 1000:
            raise CommandError("--size mínimo 1000 (hacen falta varios médicos por centro).")
        if Doctor.objects.filter(email__endswith=BULK_EMAIL).exists():
            self.stdout.write("La carga masiva ya está hecha; no se duplica.")
        else:
            with transaction.atomic():
                self._catalogs()
                with connection.cursor() as cur:
                    for label, sql in self._statements(size):
                        self.stdout.write(f"  {label}…")
                        cur.execute(sql)
        self._report()

    # ---------- catálogos (pocas filas, con el ORM) ----------

    def _catalogs(self):
        shifts = {
            "morning": Shift.objects.get_or_create(name="morning", defaults={"start_time": time(7, 30), "end_time": time(13, 30)})[0],
            "afternoon": Shift.objects.get_or_create(name="afternoon", defaults={"start_time": time(13, 30), "end_time": time(19, 30)})[0],
            "night": Shift.objects.get_or_create(name="night", defaults={"start_time": time(19, 30), "end_time": time(7, 30)})[0],
        }
        specialties = [Specialty.objects.get_or_create(name=name)[0] for name in SPECIALTIES]
        for i, (name, level) in enumerate(HOSPITALS):
            hospital, _ = Hospital.objects.get_or_create(name=name, defaults={"level": level, "address": "Santa Cruz de la Sierra"})
            # 1er nivel: mañana y tarde. 1er nivel integral, 2do y 3er nivel: las 24 horas
            offered = ["morning", "afternoon"] if hospital.level == "1" else ["morning", "afternoon", "night"]
            for shift in offered:
                HospitalShift.objects.get_or_create(hospital=hospital, shift=shifts[shift])
            if hospital.level in ("2", "3"):  # solo 2do y 3er nivel tienen especialidades de internación
                for k in range(8):
                    HospitalSpecialty.objects.get_or_create(hospital=hospital, specialty=specialties[(i + k) % len(specialties)])

    # ---------- filas transaccionales (SQL dentro de PostgreSQL) ----------

    def _statements(self, n_rows):
        tz = "America/La_Paz"
        return [
            ("puestos de los centros y hospitales", f"""
                CREATE TEMP TABLE slot_center ON COMMIT DROP AS
                  SELECT row_number() OVER (ORDER BY h.id_hospital, s.start_time) AS k, h.id_hospital, s.id_shift
                  FROM hospitals h JOIN hospital_shifts hs ON hs.id_hospital = h.id_hospital JOIN shifts s ON s.id_shift = hs.id_shift
                  WHERE h.level IN ('1', '1_integral');
                CREATE TEMP TABLE slot_hospital ON COMMIT DROP AS
                  SELECT row_number() OVER (ORDER BY h.id_hospital, s.start_time) AS k, h.id_hospital, s.id_shift
                  FROM hospitals h JOIN hospital_shifts hs ON hs.id_hospital = h.id_hospital JOIN shifts s ON s.id_shift = hs.id_shift
                  WHERE h.level IN ('2', '3');
            """),
            (f"{n_rows} médicos", f"""
                INSERT INTO doctors (email, name, id_card, contact)
                SELECT 'medico' || n || '{BULK_EMAIL}', 'Dr(a). ' || {NAME}, ({DOCTOR_CI} + n)::text,
                       '6' || lpad((n % 10000000)::text, 7, '0')
                FROM generate_series(1, {n_rows}) AS n;
            """),
            # Rol por número: primero un director por cada centro y turno (R12), luego 30 % especialistas
            # en 2do/3er nivel y el resto médicos generales en 1er nivel, en turnos que el centro ofrece.
            (f"{n_rows} asignaciones", f"""
                CREATE TEMP TABLE bulk_doctor ON COMMIT DROP AS
                  SELECT d.id_doctor, d.id_card::bigint - {DOCTOR_CI} AS n FROM doctors d WHERE d.email LIKE '%{BULK_EMAIL}';
                INSERT INTO assignments (id_doctor, id_hospital, id_shift, role, hire_date, fired_date)
                SELECT b.id_doctor, sl.id_hospital, sl.id_shift, r.role, date '2023-01-01' + (b.n % 700)::int, NULL
                FROM bulk_doctor b
                CROSS JOIN LATERAL (SELECT CASE
                    WHEN b.n <= (SELECT count(*) FROM slot_center) THEN 'director'
                    WHEN b.n % 10 < 3 THEN 'specialist'
                    ELSE 'general_practitioner' END AS role) r
                JOIN LATERAL (
                    SELECT id_hospital, id_shift FROM slot_center
                    WHERE r.role <> 'specialist' AND k = 1 + (b.n - 1) % (SELECT count(*) FROM slot_center)
                    UNION ALL
                    SELECT id_hospital, id_shift FROM slot_hospital
                    WHERE r.role = 'specialist' AND k = 1 + b.n % (SELECT count(*) FROM slot_hospital)
                ) sl ON true;
                CREATE TEMP TABLE bulk_specialist ON COMMIT DROP AS
                  SELECT row_number() OVER (ORDER BY a.id_assignment) AS k, a.id_assignment, a.id_hospital, s.start_time
                  FROM assignments a JOIN bulk_doctor b ON b.id_doctor = a.id_doctor JOIN shifts s ON s.id_shift = a.id_shift
                  WHERE a.role = 'specialist';
                CREATE TEMP TABLE bulk_gp ON COMMIT DROP AS
                  SELECT row_number() OVER (ORDER BY a.id_assignment) - 1 AS k, a.id_assignment, a.id_hospital, s.start_time
                  FROM assignments a JOIN bulk_doctor b ON b.id_doctor = a.id_doctor JOIN shifts s ON s.id_shift = a.id_shift
                  WHERE a.role = 'general_practitioner';
                CREATE TEMP TABLE bulk_director ON COMMIT DROP AS
                  SELECT a.id_hospital, min(a.id_assignment) AS id_assignment
                  FROM assignments a JOIN bulk_doctor b ON b.id_doctor = a.id_doctor
                  WHERE a.role = 'director' GROUP BY a.id_hospital;
                INSERT INTO assignment_specialties (id_assignment, id_specialty)
                SELECT bs.id_assignment, hs.id_specialty
                FROM bulk_specialist bs
                JOIN LATERAL (SELECT id_specialty, row_number() OVER (ORDER BY id) AS r
                              FROM hospital_specialties WHERE id_hospital = bs.id_hospital) hs
                  ON hs.r = 1 + bs.k % 8;
            """),
            (f"{n_rows} pacientes y expedientes (todos mayores de edad, R05)", f"""
                INSERT INTO patients (name, id_card, birthdate, sex, address, occupation, contact)
                SELECT {NAME}, ({PATIENT_CI} + n)::text,
                       date '1940-01-01' + ((n * 37) % 23000)::int,
                       CASE WHEN n % 2 = 0 THEN 'female' ELSE 'male' END,
                       ({_array(STREETS)})[1 + n % {len(STREETS)}] || ' #' || (n % 900 + 1) || ', Santa Cruz',
                       ({_array(OCCUPATIONS)})[1 + n % {len(OCCUPATIONS)}],
                       '7' || lpad((n % 10000000)::text, 7, '0')
                FROM generate_series(1, {n_rows}) AS n;
                CREATE TEMP TABLE bulk_patient ON COMMIT DROP AS
                  SELECT p.id_patient, p.id_card::bigint - {PATIENT_CI} AS n, p.address FROM patients p
                  WHERE p.id_card ~ '^1[0-9]{{7}}$' AND p.id_card::bigint > {PATIENT_CI};
                INSERT INTO clinical_files (id_patient, admission, clinical_history)
                SELECT id_patient, 'Ingreso por consulta externa.', 'Sin antecedentes de importancia.' FROM bulk_patient;
            """),
            # Una consulta por paciente, dentro del turno del especialista (R01). Día: depende del médico
            # general que la visitará, para que cada médico tenga una sola visita por día (R15).
            (f"{n_rows} consultas", f"""
                CREATE TEMP TABLE plan ON COMMIT DROP AS
                  SELECT bp.n, bp.id_patient, bp.address, bs.id_assignment AS id_specialist, bs.start_time AS sp_start,
                         g.id_assignment AS id_gp, g.id_hospital AS id_center, g.start_time AS gp_start,
                         date '2025-01-01' + ((g.k * 7 + bp.n / gc.c) % 680)::int AS day
                  FROM bulk_patient bp
                  CROSS JOIN (SELECT count(*) AS c FROM bulk_gp) gc
                  CROSS JOIN (SELECT count(*) AS c FROM bulk_specialist) sc
                  JOIN bulk_gp g ON g.k = bp.n % gc.c
                  JOIN bulk_specialist bs ON bs.k = 1 + bp.n % sc.c;
                INSERT INTO consultations (id_patient, id_specialist, reason, diagnosis, treatment, recorded_at)
                SELECT id_patient, id_specialist,
                       (ARRAY['Fiebre persistente', 'Dolor abdominal', 'Dificultad respiratoria', 'Control de diabetes',
                              'Dolor torácico', 'Herida infectada'])[1 + n % 6],
                       (ARRAY['Neumonía', 'Gastritis', 'EPOC reagudizado', 'Diabetes tipo 2 descompensada',
                              'Hipertensión arterial', 'Celulitis'])[1 + n % 6],
                       (ARRAY['Antibiótico oral por 7 días', 'Omeprazol y dieta', 'Oxigenoterapia domiciliaria',
                              'Ajuste de insulina', 'Enalapril 10 mg', 'Curaciones diarias'])[1 + n % 6],
                       ((day + sp_start + interval '30 minutes' + (n % 4) * interval '1 hour') AT TIME ZONE '{tz}')
                FROM plan;
            """),
            (f"{n_rows} evoluciones de consulta", """
                INSERT INTO evolutions (id_clinical_file, id_consultation, id_visit, assessment, observations, recorded_at)
                SELECT cf.id_clinical_file, c.id_consultation, NULL, NULL, 'Paciente estable para manejo en domicilio.',
                       c.recorded_at + interval '20 minutes'
                FROM consultations c JOIN plan p ON p.id_patient = c.id_patient
                JOIN clinical_files cf ON cf.id_patient = c.id_patient;
            """),
            # Una internación por consulta (R08) en el centro del médico general (R09). 10 % siguen activas
            # (una por paciente, R10); el resto se cerró con fecha de fin y quien visitó (R20, R21).
            (f"{n_rows} internaciones domiciliarias", """
                INSERT INTO home_hospitalizations (id_consultation, id_discharging_gp, id_designated_hospital, address,
                                                   start_date, end_date, state)
                SELECT c.id_consultation,
                       CASE WHEN p.n % 10 = 0 THEN NULL ELSE p.id_gp END,
                       p.id_center, p.address, p.day,
                       CASE WHEN p.n % 10 = 0 THEN NULL ELSE p.day + 2 + (p.n % 8)::int END,
                       CASE WHEN p.n % 10 = 0 THEN 'active'
                            WHEN p.n % 10 < 8 THEN 'discharged'
                            WHEN p.n % 10 = 8 THEN 'hospitalized'
                            ELSE 'deceased' END
                FROM consultations c JOIN plan p ON p.id_patient = c.id_patient;
            """),
            # Una visita por internación al día siguiente (R14), del director del centro (R12) a un médico
            # general de ese centro dentro de su turno (R13); el día ya separa sus visitas (R15).
            (f"{n_rows} visitas", f"""
                INSERT INTO visits (id_home_hospitalization, id_designating_director, id_designated_gp, visit_date, scheduled_at)
                SELECT h.id_home_hospitalization, d.id_assignment, p.id_gp, p.day + 1,
                       ((p.day + 1 + p.gp_start + interval '90 minutes') AT TIME ZONE '{tz}')
                FROM home_hospitalizations h
                JOIN consultations c ON c.id_consultation = h.id_consultation
                JOIN plan p ON p.id_patient = c.id_patient
                JOIN bulk_director d ON d.id_hospital = p.id_center;
            """),
            # La evolución de la visita: después de la hora (R18), del médico designado (R17), con valoración (R07)
            (f"{n_rows} evoluciones de visita", """
                INSERT INTO evolutions (id_clinical_file, id_consultation, id_visit, assessment, observations, recorded_at)
                SELECT cf.id_clinical_file, NULL, v.id_visit,
                       (ARRAY['stationary', 'expectant', 'favorable', 'unfavorable'])[1 + v.id_visit % 4],
                       'Visita domiciliaria realizada.', v.scheduled_at + interval '30 minutes'
                FROM visits v
                JOIN home_hospitalizations h ON h.id_home_hospitalization = v.id_home_hospitalization
                JOIN consultations c ON c.id_consultation = h.id_consultation
                JOIN plan p ON p.id_patient = c.id_patient
                JOIN clinical_files cf ON cf.id_patient = c.id_patient;
            """),
            # 6 mediciones por evolución, dentro del rango válido (R19); la sistólica siempre supera a la diastólica
            (f"{n_rows * 12} mediciones", """
                INSERT INTO measurements (id_evolution, id_vital_sign, value)
                SELECT e.id_evolution, vs.id_vital_sign,
                       CASE vs.name
                         WHEN 'temperature' THEN 35.5 + ((e.id_evolution * 7 + 3) % 30) / 10.0
                         WHEN 'oxygen_saturation' THEN 88 + (e.id_evolution * 11) % 13
                         WHEN 'heart_rate' THEN 55 + (e.id_evolution * 13) % 60
                         WHEN 'respiratory_rate' THEN 12 + (e.id_evolution * 17) % 14
                         WHEN 'bp_systolic' THEN 95 + (e.id_evolution * 19) % 60
                         WHEN 'bp_diastolic' THEN 60 + (e.id_evolution * 23) % 35
                       END
                FROM evolutions e
                JOIN clinical_files cf ON cf.id_clinical_file = e.id_clinical_file
                JOIN bulk_patient bp ON bp.id_patient = cf.id_patient
                CROSS JOIN vital_signs vs;
            """),
        ]

    def _report(self):
        tables = ["doctors", "assignments", "patients", "clinical_files", "consultations", "home_hospitalizations",
                  "visits", "evolutions", "measurements"]
        with connection.cursor() as cur:
            for table in tables:
                cur.execute(f"SELECT count(*) FROM {table}")
                self.stdout.write(f"{table:>22}: {cur.fetchone()[0]:>9,}".replace(",", "."))
