const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;

/** {years: 21, months: 5, days: 1} → "21 años 5 meses 1 día" */
export function formatAge({ years, months, days }) {
  return [plural(years, "año", "años"), plural(months, "mes", "meses"), plural(days, "día", "días")].join(" ");
}

export const SEX_LABEL = { male: "Masculino", female: "Femenino" };

/**
 * R01 en pantalla: ¿la hora actual cae en el turno? El turno noche cruza la medianoche.
 * Solo sirve para deshabilitar el botón: quien decide de verdad es el backend.
 */
export function isOnShift({ start_time, end_time }, now = new Date()) {
  const current = now.toTimeString().slice(0, 5);
  if (start_time < end_time) return start_time <= current && current < end_time;
  return current >= start_time || current < end_time;
}
