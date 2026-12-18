# REGLAS de negocio — Vitalia

Cada regla indica **de qué entrevista sale**, **cómo se valida**, **qué responde
la API** cuando se rompe y **dónde está su prueba**.

## Entrevistas de origen

| Id | Fecha | Personas | Evidencia |
|---|---|---|---|
| **E1** | 07/12/2026 | Persona 1: cirujano oncólogo, Hospital "El Bajío del Oriente" (2do nivel). Persona 2: médico del programa Mi Salud, Centro Médico Fátima (1er nivel). Persona 3: doctora de Telemedicina del Ministerio de Salud, Hospital "San Juan de Dios" (3er nivel) | `entrevistas-evidencia-notas/1-general.jpeg`, `2-procesos-internacion_expediente-clinico.jpeg`, `4-signos-vitales.jpeg` a `10-alertas.jpeg` |
| **E2** | 12/12/2026 | Persona 3 | `entrevistas-evidencia-notas/3-roles.jpeg`, `horarios-turnos.png` |

> Si alguna regla sale de una norma del Ministerio de Salud o de una norma
> médica que te mencionaron en la entrevista, agrégalo en la columna "Origen".

## Convenciones

- Todas las reglas viven en la **capa de servicios (dominio)** del backend que
  es dueño de la entidad. Las rutas solo llaman al servicio y traducen la
  excepción a una respuesta HTTP.
- Los valores que la organización podría cambiar (edad mínima, visitas por día,
  rangos de signos vitales, etc.) están en **un solo lugar**: una constante de
  configuración del dominio o una tabla (`vital_signs`, `shifts`). Cambiar el
  valor no toca rutas ni frontend.
- Respuestas de error con cuerpo `{"error": "<codigo>", "message": "<texto>"}`:
  - `401` **Unauthorized:** sin token o token inválido.
  - `403` **Forbidden:** el usuario no tiene el rol, no está de turno o el recurso no es suyo.
  - `404` **Not Found:** el recurso no existe.
  - `409` **Conflict:** el pedido choca con el estado actual (duplicado, ya cerrado).
  - `422` **Unprocessable Content:** los datos violan una regla de negocio.
- Pruebas: pytest, un archivo por grupo de reglas. La columna "Prueba" indica
  el archivo y el nombre del test previsto; se completa cuando exista.

---

## 1. Reglas generales de acceso

### R01 — Solo se registra dentro del propio turno

- **Origen:** E2.
- **Regla:** cualquier médico puede **ver** información fuera de su turno, pero
  solo puede **registrar** (consulta, internación, visita, evolución, alta)
  cuando la hora actual cae dentro del turno de la asignación con la que actúa.
- **Cómo se valida:** el servicio obtiene la asignación activa del médico en el
  hospital donde actúa y compara la hora actual con `shifts.start_time` /
  `shifts.end_time` (contemplando el turno noche, que cruza la medianoche).
- **Respuesta:** `403 out_of_shift`.
- **Prueba:** `tests/test_shift_rules.py::test_write_outside_shift_is_rejected`,
  `test_read_outside_shift_is_allowed`, `test_night_shift_crosses_midnight`.

### R02 — Solo médicos activos registran

- **Origen:** E2.
- **Regla:** una asignación con `fired_date` no puede registrar nada.
- **Cómo se valida:** el servicio busca la asignación con `fired_date IS NULL`.
- **Respuesta:** `403 inactive_assignment`.
- **Prueba:** `tests/test_shift_rules.py::test_fired_doctor_cannot_write`.

### R03 — Cada acción la hace su rol

- **Origen:** E2.
- **Regla:** la consulta y la internación las registra `specialist`; la visita
  la designa `director`; la evolución de visita y el alta las registra
  `general_practitioner`. Todos los roles pueden consultar el expediente
  clínico de cualquier paciente.
- **Cómo se valida:** decorador de autorización en cada endpoint más
  verificación del rol de la asignación en el servicio.
- **Respuesta:** `403 forbidden_role`.
- **Prueba:** `tests/test_authorization.py` (una fila por rol y endpoint,
  parametrizada).

### R04 — Cada asignación trabaja sobre su hospital

- **Origen:** E2.
- **Regla:** todo médico actúa a través de su asignación activa y solo ve y
  registra consultas, internaciones y visitas del hospital de esa asignación.
  La excepción es el expediente clínico, que se consulta desde cualquier
  hospital.
- **Cómo se valida:** el servicio obtiene la asignación activa del médico del
  token (`doctors.user_sub` → `assignments` sin `fired_date`) y filtra o
  compara por su `id_hospital`.
- **Respuesta:** listados filtrados; al acceder a un recurso de otro hospital,
  `403 resource_not_in_your_hospital`.
- **Prueba:** `tests/test_authorization.py::test_cannot_access_other_hospital`,
  `test_clinical_file_visible_from_any_hospital`.

---

## 2. Consulta

### R05 — Paciente adulto

- **Origen:** E1.
- **Regla:** el paciente debe existir y tener 18 años o más a la fecha de la
  consulta.
- **Cómo se valida:** servicio de consultas; edad calculada con
  `patients.birthdate`. La edad mínima es la constante `MIN_PATIENT_AGE = 18`.
- **Respuesta:** `404 patient_not_found` / `422 patient_underage`.
- **Prueba:** `tests/test_consultations.py::test_underage_patient_rejected`,
  `test_patient_turning_18_today_accepted`.

### R06 — Una evolución por consulta

- **Origen:** E1.
- **Regla:** cada consulta tiene exactamente una evolución; no se registra una
  segunda.
- **Cómo se valida:** servicio + `UNIQUE (id_consultation)` en `evolutions`.
- **Respuesta:** `409 consultation_evolution_exists`.
- **Prueba:** `tests/test_evolutions.py::test_second_consultation_evolution_rejected`.

### R07 — La evolución de la consulta no lleva valoración

- **Origen:** E1.
- **Regla:** la valoración (`assessment`: stationary, expectant, favorable,
  unfavorable) solo se registra en la evolución de una **visita**. En la
  evolución de una consulta debe quedar vacía.
- **Cómo se valida:** servicio + `CHECK ((id_consultation IS NOT NULL AND assessment IS NULL) OR (id_visit IS NOT NULL AND assessment IS NOT NULL))`.
- **Respuesta:** `422 assessment_not_allowed` / `422 assessment_required`.
- **Prueba:** `tests/test_evolutions.py::test_consultation_evolution_without_assessment`,
  `test_visit_evolution_requires_assessment`.

---

## 3. Internación domiciliaria

### R08 — Una internación por consulta

- **Origen:** E1.
- **Regla:** una consulta origina como máximo una internación domiciliaria.
- **Cómo se valida:** servicio + `UNIQUE (id_consultation)` en `home_hospitalizations`.
- **Respuesta:** `409 hospitalization_exists_for_consultation`.
- **Prueba:** `tests/test_hospitalizations.py::test_second_hospitalization_same_consultation`.

### R09 — El seguimiento lo hace un centro de 1er nivel

- **Origen:** E1.
- **Regla:** el hospital designado para el seguimiento debe ser de 1er nivel
  o de 1er nivel integral.
- **Cómo se valida:** servicio + clave foránea compuesta a `hospitals(id_hospital, level)` con `CHECK level IN ('1', '1_integral')`.
- **Respuesta:** `422 hospital_not_first_level`.
- **Prueba:** `tests/test_hospitalizations.py::test_designated_hospital_must_be_first_level`.

### R10 — Una sola internación activa por paciente

- **Origen:** E1.
- **Regla:** un paciente no puede tener dos internaciones domiciliarias activas.
- **Cómo se valida:** servicio + índice único parcial `(id_patient) WHERE state = 'active'`.
- **Respuesta:** `409 patient_already_hospitalized`.
- **Prueba:** `tests/test_hospitalizations.py::test_patient_with_active_hospitalization`.

### R11 — Una internación cerrada no se modifica

- **Origen:** E1.
- **Regla:** una internación en estado distinto de `active` no admite visitas,
  evoluciones ni un segundo cierre.
- **Cómo se valida:** máquina de estados en el servicio: solo `active` →
  `discharged | hospitalized | deceased`.
- **Respuesta:** `409 hospitalization_closed`.
- **Prueba:** `tests/test_hospitalizations.py::test_closed_hospitalization_rejects_visit`,
  `test_closed_hospitalization_rejects_discharge`.

---

## 4. Designación de visitas

### R12 — El director solo ve y gestiona su centro

- **Origen:** E2.
- **Regla:** el director solo ve las internaciones activas asignadas al centro
  de salud donde trabaja, y solo designa visitas sobre ellas.
- **Cómo se valida:** el servicio filtra por el `id_hospital` de la asignación
  del director y lo compara con `id_designated_hospital`.
- **Respuesta:** listado filtrado; al designar, `403 hospitalization_not_in_your_center`.
- **Prueba:** `tests/test_visits.py::test_director_cannot_see_other_center`,
  `test_director_cannot_assign_other_center`.

### R13 — Médico designado válido

- **Origen:** E1 / E2.
- **Regla:** el médico designado debe, a la vez: tener rol
  `general_practitioner`, estar activo, trabajar en el mismo centro que el
  director y estar de turno a la hora programada de la visita.
- **Cómo se valida:** servicio de visitas.
- **Respuesta:** `422 invalid_designated_doctor` (con el motivo en `message`).
- **Prueba:** `tests/test_visits.py::test_designated_must_be_gp`,
  `test_designated_must_be_active`, `test_designated_same_center`,
  `test_designated_on_shift_at_scheduled_time`.

### R14 — Una visita por día por internación

- **Origen:** E1 / E2.
- **Regla:** cada internación activa recibe **una y solo una** visita por día.
  El sistema impide la segunda; la falta de visita en un día se muestra como
  pendiente en la pantalla del director.
- **Cómo se valida:** servicio + `UNIQUE (id_home_hospitalization, visit_date)`.
  El límite es la constante `MAX_VISITS_PER_DAY = 1`.
- **Respuesta:** `409 visit_already_scheduled_today`.
- **Prueba:** `tests/test_visits.py::test_second_visit_same_day_rejected`.

### R15 — Una visita por turno por médico general

- **Origen:** E1.
- **Regla:** un médico general tiene como máximo una visita por turno suyo.
- **Cómo se valida:** servicio + `UNIQUE (id_designated_gp, visit_date)`.
- **Respuesta:** `409 doctor_already_has_visit`.
- **Prueba:** `tests/test_visits.py::test_gp_one_visit_per_shift`.

---

## 5. Evolución de la visita

### R16 — Fuente única de la evolución

- **Origen:** E1.
- **Regla:** una evolución proviene de una consulta o de una visita, nunca de
  ambas ni de ninguna.
- **Cómo se valida:** `CHECK ((id_consultation IS NOT NULL) <> (id_visit IS NOT NULL))`; el servicio arma la evolución desde un solo origen.
- **Respuesta:** `422 invalid_evolution_source`.
- **Prueba:** `tests/test_evolutions.py::test_evolution_single_source`.

### R17 — Solo el médico designado registra la evolución

- **Origen:** E2.
- **Regla:** la evolución de una visita la registra únicamente el médico
  general designado a esa visita.
- **Cómo se valida:** servicio compara la asignación del token con `id_designated_gp`.
- **Respuesta:** `403 not_designated_doctor`.
- **Prueba:** `tests/test_evolutions.py::test_other_gp_cannot_register`.

### R18 — Una evolución por visita, no antes de la hora

- **Origen:** E1.
- **Regla:** una visita admite como máximo una evolución, y no se registra
  antes de `scheduled_at`.
- **Cómo se valida:** servicio + `UNIQUE (id_visit)` en `evolutions`.
- **Respuesta:** `409 visit_evolution_exists` / `422 visit_not_started`.
- **Prueba:** `tests/test_evolutions.py::test_second_visit_evolution_rejected`,
  `test_evolution_before_scheduled_time_rejected`.

### R19 — Signos vitales completos y en rango

- **Origen:** E1.
- **Regla:** cada evolución registra los 5 signos vitales (6 mediciones:
  temperatura, frecuencia cardíaca, frecuencia respiratoria, saturación de
  oxígeno, presión sistólica y diastólica), cada uno una sola vez y dentro de
  su rango válido.
- **Cómo se valida:** servicio lee los rangos de la tabla `vital_signs` (cambiar
  un rango = actualizar una fila) + `UNIQUE (id_evolution, id_vital_sign)`.
- **Respuesta:** `422 missing_vital_sign` / `422 vital_sign_out_of_range`.
- **Prueba:** `tests/test_evolutions.py::test_missing_vital_sign`,
  `test_value_out_of_range`, `test_systolic_lower_than_diastolic` _(si se agrega)_.

---

## 6. Alta (cierre de la internación)

### R20 — Quién da de alta

- **Origen:** E2.
- **Regla:** solo cierra la internación un médico general que haya realizado
  al menos una visita a esa internación (con evolución registrada).
- **Cómo se valida:** servicio busca una visita con evolución de ese médico.
- **Respuesta:** `403 no_visit_to_hospitalization`.
- **Prueba:** `tests/test_discharge.py::test_gp_without_visit_cannot_discharge`.

### R21 — Estado final y fecha

- **Origen:** E1.
- **Regla:** solo una internación `active` se cierra; el cierre fija
  `end_date` y uno de los estados `discharged`, `hospitalized` o `deceased`.
- **Cómo se valida:** máquina de estados del servicio + `CHECK` de coherencia
  entre `state` y `end_date`.
- **Respuesta:** `409 hospitalization_closed` / `422 invalid_final_state`.
- **Prueba:** `tests/test_discharge.py::test_discharge_sets_end_date`,
  `test_invalid_final_state`.

---

## Resumen

| Regla | Grupo | Origen | Código HTTP | Prueba |
|---|---|---|---|---|
| R01 | Acceso | E1, E2 | 403 | `test_shift_rules.py` |
| R02 | Acceso | E2 | 403 | `test_shift_rules.py` |
| R03 | Acceso | E2 | 403 | `test_authorization.py` |
| R04 | Acceso | E2 | 403 | `test_authorization.py` |
| R05 | Consulta | E1 | 404 / 422 | `test_consultations.py` |
| R06 | Consulta | E1 | 409 | `test_evolutions.py` |
| R07 | Consulta | E1 | 422 | `test_evolutions.py` |
| R08 | Internación | E1 | 409 | `test_hospitalizations.py` |
| R09 | Internación | E1 | 422 | `test_hospitalizations.py` |
| R10 | Internación | E1 | 409 | `test_hospitalizations.py` |
| R11 | Internación | E1 | 409 | `test_hospitalizations.py` |
| R12 | Visitas | E2 | 403 | `test_visits.py` |
| R13 | Visitas | E1, E2 | 422 | `test_visits.py` |
| R14 | Visitas | E1, E2 | 409 | `test_visits.py` |
| R15 | Visitas | E1 | 409 | `test_visits.py` |
| R16 | Evolución | E1 | 422 | `test_evolutions.py` |
| R17 | Evolución | E2 | 403 | `test_evolutions.py` |
| R18 | Evolución | E1 | 409 / 422 | `test_evolutions.py` |
| R19 | Evolución | E1 | 422 | `test_evolutions.py` |
| R20 | Alta | E2 | 403 | `test_discharge.py` |
| R21 | Alta | E1 | 409 / 422 | `test_discharge.py` |
