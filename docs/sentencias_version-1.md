# REGLAS

Dominio → Organización → Sistema Público de Salud

Hospital → 1er nivel, 1er nivel integral, 2do nivel, 3er nivel

descartado, fuera del alcance

1. REGLA
    
    si trabajara con carpetas y lapiceras
    
2. REGLA
    
    se puede cambiar valor de la regla sin cambiar la tecnología
    

1. ¿quién la decide? comunicada mediante alguien del dominio durante las entrevistas
- REGLA
    
    ministerio de salud
    
    hospital
    
    norma médica
    
- NO REGLA
    
    yo
    

1. estructura del modelo
    
    (1 x tiene * y)
    

1. REGLA
    
    ¿alguien del dominio?
    
    - doctora en telemedicina 3er nivel (San Juan de Dios)
    - doctor Mi Salud de 1er nivel 
    (Centro Médico Fátima)
    - cirujano oncólogo en 2do nivel (Hospital Bajío del Oriente)

# Sentencias

1 hospital puede tener 3 turnos: mañana, tarde y noche

Cada hospital establece sus propias horas de ingreso y salida para cada turno, sin embargo por simplicidad se tomará el horario indicado como general en una entrevista.

Normalmente se manejan con estos horarios: (7:30-13:30), (13:30-19:30),  (19:30-7:30).

a pesar que se escriban en las sentencias → al relacionar 1 hospital con sus especialidades, solo se tomaran en cuenta las especialidades en las que <u>ofrece internación</u>

1 hospital 1er nivel atiende 12 hrs (2 turnos)
1 hospital 1er nivel no atiende ni ofrece internación para especialidades

1 hospital 1er nivel integral atiende 24 hrs (3 turnos)
1 hospital 1er nivel integral atiende * especialidades y no ofrece internación para especialidades

1 hospital 2do nivel atiende 24 hrs (3 turnos)
1 hospital 2do nivel atiende * especialidades y ofrece internación para 4 especialidades (medicina interna, pediatría, cirugía, ginecología/obstetricia)

1 hospital 3er nivel atiende 24 hrs (3 turnos)
1 hospital 3er nivel atiende * especialidades y ofrece internación para * especialidades

1 hospital 4to nivel atiende 24 hrs (3 turnos)
1 hospital 4to nivel atiende 1 especialidad y ofrece internación a esa misma especialidad
1 hospital 4to nivel atiende * sub-especialidades correspondientes a su especialidad

1 hospital tiene personal médico

El personal médico de 1 hospital consiste de * puestos de trabajo (roles) → por ejemplo: médico general, médico especialista, jefe de servicio, director del hospital, etc.

Solo se tomarán en cuenta los roles involucrados en el alcance de la aplicación: 

- hospital 2do nivel → jefe de servicio y médico especialista
- hospital 1er nivel → director y médico general

1 hospital 1er nivel y 1er nivel integral tiene 1 director en cada turno
1 hospital 2do nivel tiene 1 jefe de servicio para cada especialidad donde ofrece internación (4 especialidades) en cada turno 
1 hospital 3er nivel tiene 1 jefe de servicio para cada especialdiad donde ofrece internación en cada turno 

1 hospital 1er nivel tiene * médicos generales en cada turno
1 hospital 2do nivel tiene * médicos especialistas en cada turno
1 hospital 3er nivel tiene * médicos especialistas en cada turno

1 médico general no puede atender ninguna especialidad
1 director no puede atender ninguna especialidad
1 médico especialista puede trabajar en * especialidades (2 especialidades ya que es imposible trabajar 3 turnos que son 24 hrs todos los días)
1 médico jefe de servicio puede trabajar en * espeicalides (2 especialidades ya que es imposible trabajar 3 turnos que son 24 hrs todos los días)

médico = médico que forma parte del <u>personal médico</u>
médico activo = contratado y trabajando en el hospital

1 médico activo tiene fecha de contratación pero no fecha de despido
1 médico no activo titne fecha de despido registrado

1 médico puede trabajar en * hospitales con igual o diferente rol (2 hospitales ya que es imposible trabajar 3 turnos que son 24 hrs todos los días)
1 médico puede trabajar 2 turnos si trabaja en 1 solo hospital
1 médico puede trabajar 1 solo turno si trabaja en 2 hospitales
(por ejemplo hospital 3er nivel turno mañana como médico especialista en neumología, hospital de 2do nivel turno tarde como médico especialista en medicina interna)

por simplicidad → 1 médico puede trabajar 1 solo turno en cada hospital que trabaje → es decir que si trabaja en 1 solo hospital no puede tener registrado 2 turnos

1 médico especialista atiende * consultas
1 paciente puede hacer * consultas

1 paciente atendido o internado debe ser adulto (mayor a 18 años) → esto porque los valores de los umbrales de alerta para los signos vitales corresponden a adultos, estos valores varían para niños

1 paciente recibe atención médica mediante consulta por 1 médico especialista
1 médico especialista registra solo 1 evolución durante la consulta → 1 consulta corresponde a 1 evolución registrada
1 médico especialista puede determinar/asignar o no 1 internación en casa al paciente después de su consulta
1 médico especialista le asigna a 1 internación en casa 1 hospital 1er nivel al paciente → 1 paciente tiene 1 hospital de 1er nivel asignado que le dará seguimiento

1 hospital 1er nivel tiene * internaciones en casa asignadas a las cuales debe dar seguimiento a través de visitas

1 director designa a 1 médico general que este de turno a realizar 1 visita
1 médico general puede registrar 1 sola evolución por visita → 1 visita corresponde a 1 sola evolución registrada

por simplicidad → 1 médico general puede ser asignado a 1 sola visita en 1 turno suyo → por tanto 1 director no puede designar * visitas a 1 médico general para que haga en 1 turno, esto porque no está dentro del alcance manejar horarios solapados (1 médico general designado a hacer 2 visitas a la misma hora)

1 internación en casa termina cuando se registra 1 fecha fin para la misma
1 paciente internado en casa puede ser dado de alta (internación en casa termina) de 3 formas:

- de alta              → el paciente mejoró
- hospitalizado → el paciente empeoró
- defunción       → el paciente falleció

1 evolución tiene 3 fuentes posibles: la consulta, la visita de la internación en casa, la visita de la internación en el hospital (hospitalización)

está fuera del alcance del proyecto la hospitalización, por tanto solo se toman las primeras 2 fuentes

1 control de signos vitales (CSV) corresponde a 1 evolución
1 CSV consiste en la medición de 5 signos vitales
1 signo vital tiene 1 rango válido
1 signo vital tiene 1 rango normal dentro de ese rango válido
1 signo vital tiene * umbrales fuera del rango normal pero dentro del rango válido con niveles de alerta diferentes según el signo vital

1 paciente tiene 1 solo expediente clínico → el expediente clínico se abre (se crea) cuando se registra al paciente por primera vez
1 expediente clínico consiste de:

- 1 admisión → identificación y datos generales
    - por simplicidad → se toma este campo como 1 string aunque lo correcto sería tener varios campos
- 1 historia clínica → anamnesis, una exploración física
    - por simplicidad → se toma este campo como 1 string aunque lo correcto sería tener varios campos
- * evoluciones → CSV, estado actual del paciente, observaciones, tratamiento
- * indicaciones médicas → posición, hidratación, control de glicemia, antibióticos (ATB), metamizol (fiebre), solicitudes de laboratorios, solicitudes de rayos x
no entra en el alcance del proyecto
- * anexos → resultados de laboratorios solicitados en las indicaciones médicas
no entra en el alcance del proyecto

1 jefe de servicio puede ver todas las internaciones en casa que fueron registradas por 1 médico especialista correspondiente a su especialidad
El personal médico de 1 hospital puede ver el expediente clínico de todos los pacientes registrados 
→ ejemplo 1, Maria se atendió en hospital X de 1er nivel, pero fue referida a hospital Y de 3er nivel porque no tenía internación en esa especialidad
→ ejemplo 2, Maria se atendió en hospital Z de 2do nivel, se interno en casa, empeoró entonces fue hospitalizada a hospital W de 3er nivel

1 médico general puede solicitar 1 interconsulta (mediante telemedicina) con el médico especialista tratante (el que interno al paciente) para dar indicaciones, si el médico especialista tratante no está de turno, el jefe de servicio de la especialidad debe atender a la interconsulta

# Diagramas

#### Procesos descritos en las entrevistas

![  1. proceso actual de internación en hospital descrita](Diagram.drawio.svg)

  1. proceso actual de internación en hospital descrita

![2. proceso esperado de internación en casa descrita](Diagram.drawio%201.svg)

2. proceso esperado de internación en casa descrita

#### Proceso de acuerdo al alcance

![Diagram.drawio.svg](Diagram.drawio%202.svg)