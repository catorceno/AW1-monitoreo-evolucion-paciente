# Historias de usuario — Vitalia

Cada historia indica el **rol**, **lo que necesita**, **para qué**, sus
**criterios de aceptación** y la **entrevista** de la que sale. La columna
"Reglas" enlaza con `REGLAS.md`.

Entrevistas: **E1** (07/12/2026, personas 1, 2 y 3) y **E2** (12/12/2026,
persona 3). Ver `REGLAS.md` → "Entrevistas de origen".

## Resumen

| HU | Rol | Título | Entrevista | Reglas |
|---|---|---|---|---|
| HU-01 | Todos | Iniciar sesión | E1, E2 | R02, R04 |
| HU-02 | Todos | Consultar el expediente clínico de un paciente | E1 | R04 |
| HU-03 | `specialist` | Ver mis consultas | E2 | R04 |
| HU-04 | `specialist` | Registrar una consulta | E1, E2 | R01, R02, R03, R05 |
| HU-05 | `specialist` | Registrar la evolución de la consulta | E1 | R06, R07, R16, R19 |
| HU-06 | `specialist` | Internar al paciente en su domicilio | E1, E2 | R08, R09, R10 |
| HU-07 | `director` | Ver las internaciones activas de mi centro | E1, E2 | R04, R12, R14 |
| HU-08 | `director` | Designar una visita | E1, E2 | R01, R11, R13, R14, R15 |
| HU-09 | `general_practitioner` | Ver mis visitas pendientes | E2 | R04 |
| HU-10 | `general_practitioner` | Registrar la evolución de una visita | E1, E2 | R01, R07, R11, R16, R17, R18, R19 |
| HU-11 | `general_practitioner` | Ver las internaciones que visité | E2 | R04 |
| HU-12 | `general_practitioner` | Cerrar una internación | E1, E2 | R01, R11, R20, R21 |

---

## Todos los roles

### HU-01 — Iniciar sesión

- **Entrevista:** E1 (el personal de salud accede a una base de datos digital
  con la internación, `2-procesos-internacion_expediente-clinico.jpeg`) y E2
  (roles, `3-roles.jpeg`).
- **Reglas:** R02, R04.

Como **médico** (especialista, director o médico general) quiero **iniciar
sesión con GitHub, Google o usuario y contraseña** para **trabajar en Vitalia
con el rol y el hospital de mi asignación activa**.

- **CA1:** Dado un médico registrado con asignación activa, cuando inicia
  sesión con cualquiera de los tres métodos, entonces entra a las pantallas de
  su rol y ve el nombre de su hospital junto al logo.
- **CA2:** Dado un médico cuya asignación tiene `fired_date`, cuando inicia
  sesión, entonces ve un mensaje de que no tiene acceso y no entra a ninguna
  pantalla.
- **CA3:** Dada una persona cuyo correo no corresponde a ningún médico, cuando
  inicia sesión, entonces ve un mensaje de que no tiene acceso.
- **CA4:** Dado un médico con sesión iniciada, cuando cierra sesión y entra
  otro usuario, entonces no queda visible ningún dato del usuario anterior.
- **CA5:** Dado un médico de un rol, cuando intenta abrir la ruta de otro rol,
  entonces no puede entrar y la API responde `403`.

### HU-02 — Consultar el expediente clínico de un paciente

- **Entrevista:** E1 (`2-procesos-internacion_expediente-clinico.jpeg`:
  expediente con admisión, historia clínica y evoluciones; el paciente puede
  pasar por varios hospitales).
- **Reglas:** R04 (excepción: el expediente se ve desde cualquier hospital).

Como **médico** quiero **buscar a un paciente por CI y ver su expediente
clínico** para **conocer su admisión, su historia clínica y todas sus
evoluciones, sin importar en qué hospital se registraron**.

- **CA1:** Dado un paciente registrado, cuando busco su CI, entonces veo su
  admisión, su historia clínica y sus evoluciones ordenadas por fecha, con los
  signos vitales, la valoración (si la tiene) y las observaciones.
- **CA2:** Dado un paciente atendido en otro hospital, cuando abro su
  expediente, entonces veo también esas evoluciones.
- **CA3:** Dado un CI que no existe, cuando lo busco, entonces veo un mensaje
  de "sin resultados".
- **CA4:** Dado un médico fuera de su turno, cuando abre un expediente,
  entonces puede verlo (solo lectura).
- **CA5:** Dado un paciente, cuando veo su expediente, entonces su edad se
  muestra en años, meses y días.

---

## Especialista (hospital de 2do o 3er nivel)

### HU-03 — Ver mis consultas

- **Entrevista:** E2 (`3-roles.jpeg`: médico especialista tratante).
- **Reglas:** R04.

Como **especialista** quiero **ver la lista de las consultas que registré y
abrir el detalle de cada una** para **revisar su evolución y saber si el
paciente quedó internado en su domicilio**.

- **CA1:** Dado un especialista, cuando abre "Mis consultas", entonces ve solo
  sus consultas del hospital de su asignación, paginadas y ordenadas en el
  servidor, de la más reciente a la más antigua.
- **CA2:** Dado que filtra por CI del paciente, cuando cambia el filtro varias
  veces seguidas, entonces ve los resultados del último filtro.
- **CA3:** Dada una consulta, cuando abre el detalle, entonces ve el motivo,
  el diagnóstico, el tratamiento, la evolución y, si existe, la internación
  con su estado.
- **CA4:** Dado que no tiene consultas, cuando abre la lista, entonces ve un
  mensaje de lista vacía y no una pantalla en blanco.

### HU-04 — Registrar una consulta

- **Entrevista:** E1 (`2-procesos…jpeg`: motivo de consulta, diagnóstico,
  tratamiento) y E2.
- **Reglas:** R01, R02, R03, R05.

Como **especialista** quiero **buscar al paciente por CI y registrar el
motivo, el diagnóstico y el tratamiento de la consulta** para **dejar
constancia de la atención en su expediente**.

- **CA1:** Dado un especialista de turno, cuando busca un CI existente,
  entonces ve la ficha del paciente (nombre, edad, sexo) y puede seguir.
- **CA2:** Dado un paciente menor de 18 años, cuando intenta registrar la
  consulta, entonces la API responde `422 patient_underage`.
- **CA3:** Dado un especialista fuera de su turno, cuando intenta registrar,
  entonces la API responde `403 out_of_shift` y el botón aparece deshabilitado.
- **CA4:** Dado un formulario incompleto, cuando intenta enviarlo, entonces ve
  qué campo falta antes de enviar, y si el servidor lo rechaza no pierde lo
  que escribió.

### HU-05 — Registrar la evolución de la consulta

- **Entrevista:** E1 (`4-signos-vitales.jpeg` a `9-presion-arterial.jpeg`).
- **Reglas:** R06, R07, R16, R19.

Como **especialista** quiero **registrar los signos vitales y las
observaciones de la consulta** para **que el expediente tenga el estado del
paciente al momento de internarlo**.

- **CA1:** Dada una consulta sin evolución, cuando registra los 6 valores
  (temperatura, frecuencia cardíaca, frecuencia respiratoria, saturación,
  presión sistólica y diastólica) y las observaciones, entonces la evolución
  queda guardada y aparece en el expediente.
- **CA2:** Dado un valor fuera del rango válido, cuando intenta guardar,
  entonces ve el error junto al campo y la API responde
  `422 vital_sign_out_of_range`.
- **CA3:** Dada una consulta que ya tiene evolución, cuando intenta registrar
  otra, entonces la API responde `409 consultation_evolution_exists`.
- **CA4:** Dada la evolución de una consulta, cuando se muestra el formulario,
  entonces no aparece el selector de valoración.
- **CA5:** Dado que escribe un valor de signo vital, cuando el valor sale del
  rango normal, entonces el campo se marca con el nivel de alerta del umbral
  correspondiente (`thresholds`) mientras escribe, sin impedir el envío si el
  valor está dentro del rango válido.

### HU-06 — Internar al paciente en su domicilio

- **Entrevista:** E1 (`2-procesos…jpeg`: internación en casa con seguimiento
  por el centro de salud de 1er nivel) y E2.
- **Reglas:** R08, R09, R10.

Como **especialista** quiero **internar al paciente en su domicilio y
designar el centro de salud que hará el seguimiento** para **que el
director de ese centro organice las visitas**.

- **CA1:** Dada una consulta con evolución y sin internación, cuando elige un
  centro de 1er nivel o 1er nivel integral y la dirección, entonces se crea la
  internación en estado `active` con fecha de inicio.
- **CA2:** Dada una consulta que ya tiene internación, cuando intenta crear
  otra, entonces la API responde `409 hospitalization_exists_for_consultation`
  y el botón "+ Internación en casa" no aparece.
- **CA3:** Dado un paciente con otra internación activa, cuando intenta
  internarlo, entonces la API responde `409 patient_already_hospitalized`.
- **CA4:** Dado un hospital de 2do o 3er nivel, cuando intenta designarlo,
  entonces la API responde `422 hospital_not_first_level` (y la lista solo
  ofrece centros de 1er nivel).

---

## Director (centro de salud de 1er nivel)

### HU-07 — Ver las internaciones activas de mi centro

- **Entrevista:** E1 (`2-procesos…jpeg`: el director designa la visita) y E2
  (`3-roles.jpeg`: director del CS de 1er nivel).
- **Reglas:** R04, R12, R14.

Como **director** quiero **ver las internaciones activas asignadas a mi
centro y cuáles aún no tienen visita hoy** para **saber a quién debo
designar una visita**.

- **CA1:** Dado un director, cuando abre "Internaciones en casa", entonces ve
  solo las internaciones activas de su centro, paginadas en el servidor.
- **CA2:** Dada una internación sin visita para el día, cuando se muestra la
  lista, entonces aparece marcada como pendiente y con el botón "Designar
  visita" habilitado.
- **CA3:** Dada una internación que ya tiene visita ese día, cuando se muestra
  la lista, entonces el botón "Designar visita" está deshabilitado.
- **CA4:** Dada una internación de otro centro, cuando el director intenta
  abrirla por URL, entonces la API responde `403`.

### HU-08 — Designar una visita

- **Entrevista:** E1 (`2-procesos…jpeg`: "director designa visita médica
  domiciliaria según médico de turno disponible") y E2.
- **Reglas:** R01, R11, R13, R14, R15.

Como **director** quiero **elegir un médico general de mi centro y la hora
de la visita** para **que la internación tenga su seguimiento del día**.

- **CA1:** Dado un director de turno y una internación activa sin visita ese
  día, cuando elige un médico general activo de su centro que está de turno a
  esa hora, entonces la visita queda registrada y la internación deja de
  aparecer como pendiente, sin recargar la página.
- **CA2:** Dado un médico que no es general, no está activo, es de otro centro
  o no está de turno a esa hora, cuando intenta designarlo, entonces la API
  responde `422 invalid_designated_doctor` (y la lista solo ofrece médicos
  válidos).
- **CA3:** Dado un médico general que ya tiene una visita en ese turno, cuando
  intenta designarlo, entonces la API responde `409 doctor_already_has_visit`.
- **CA4:** Dada una internación que ya tiene visita ese día, cuando intenta
  designar otra, entonces la API responde `409 visit_already_scheduled_today`.
- **CA5:** Dada una visita en el turno noche (1er nivel integral), cuando se
  programa después de medianoche, entonces cuenta para el día en que empezó
  el turno.

---

## Médico general (centro de salud de 1er nivel)

### HU-09 — Ver mis visitas pendientes

- **Entrevista:** E2 (`3-roles.jpeg`: médico de turno designado).
- **Reglas:** R04.

Como **médico general** quiero **ver las visitas que me designaron y aún no
tienen evolución** para **saber a qué domicilio ir y a qué hora**.

- **CA1:** Dado un médico general, cuando abre "Mis visitas", entonces ve solo
  sus visitas sin evolución, con paciente, dirección y hora, ordenadas por
  hora.
- **CA2:** Dada una visita con evolución registrada, cuando se muestra la
  lista, entonces ya no aparece.
- **CA3:** Dado que no tiene visitas pendientes, cuando abre la lista,
  entonces ve un mensaje de lista vacía.

### HU-10 — Registrar la evolución de una visita

- **Entrevista:** E1 (`1-general.jpeg`: valoración estacionaria, expectante,
  favorable, desfavorable; `4-signos-vitales.jpeg` a `9-presion-arterial.jpeg`)
  y E2 (`3-roles.jpeg`: el médico designado escribe el reporte).
- **Reglas:** R01, R07, R11, R16, R17, R18, R19.

Como **médico general** quiero **registrar los signos vitales, la valoración
y las observaciones de la visita** para **que el especialista y el resto del
personal vean cómo evoluciona el paciente**.

- **CA1:** Dada una visita suya cuya hora ya llegó, cuando registra los 6
  valores, la valoración y las observaciones, entonces la evolución aparece en
  el expediente y la visita sale de "pendientes".
- **CA2:** Dada una visita cuya hora aún no llegó, cuando intenta registrar,
  entonces la API responde `422 visit_not_started`.
- **CA3:** Dada una visita designada a otro médico, cuando intenta registrar,
  entonces la API responde `403 not_designated_doctor`.
- **CA4:** Dada una visita que ya tiene evolución, cuando intenta registrar
  otra, entonces la API responde `409 visit_evolution_exists`.
- **CA5:** Dado que no elige una valoración, cuando intenta enviar, entonces
  ve el error antes de enviar y la API responde `422 assessment_required`.
- **CA6:** Dado que escribe un valor de signo vital, cuando el valor sale del
  rango normal, entonces el campo se marca con el nivel de alerta del umbral
  correspondiente (`thresholds`) mientras escribe, sin impedir el envío si el
  valor está dentro del rango válido.

### HU-11 — Ver las internaciones que visité

- **Entrevista:** E2.
- **Reglas:** R04.

Como **médico general** quiero **ver las internaciones en las que hice al
menos una visita** para **elegir cuál cerrar y revisar su evolución**.

- **CA1:** Dado un médico general, cuando abre "Mis internaciones", entonces ve
  las internaciones donde registró al menos una evolución, con su estado,
  paginadas y filtrables por estado en el servidor.
- **CA2:** Dada una internación, cuando la abre, entonces llega a su
  expediente clínico.

### HU-12 — Cerrar una internación

- **Entrevista:** E1 (`1-general.jpeg`: alta, hospitalización, defunción) y E2.
- **Reglas:** R01, R11, R20, R21.

Como **médico general** quiero **cerrar la internación como alta,
hospitalización o defunción** para **que conste cómo terminó el seguimiento
del paciente**.

- **CA1:** Dada una internación activa en la que hizo al menos una visita,
  cuando elige uno de los tres estados finales y confirma, entonces la
  internación queda cerrada con fecha de fin y su nombre como quien la cerró.
- **CA2:** Dado un médico general que no visitó esa internación, cuando
  intenta cerrarla, entonces la API responde `403 no_visit_to_hospitalization`.
- **CA3:** Dada una internación ya cerrada, cuando intenta cerrarla otra vez o
  designarle una visita, entonces la API responde `409 hospitalization_closed`.
- **CA4:** Dada una internación cerrada, cuando el director abre su lista,
  entonces ya no aparece entre las activas, sin recargar la página.
