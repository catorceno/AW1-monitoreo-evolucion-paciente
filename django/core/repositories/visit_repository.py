from ..models import Visit


def hospitalization_has_visit_on(hospitalization_id, day):
    return Visit.objects.filter(home_hospitalization_id=hospitalization_id, visit_date=day).exists()


def gp_has_visit_on(gp_id, day):
    return Visit.objects.filter(designated_gp_id=gp_id, visit_date=day).exists()


def visits_on(day, hospitalization_ids):
    """{id_internación: visita} del día, para marcar la lista de una sola vez (sin N+1)."""
    visits = Visit.objects.select_related("designated_gp__doctor").filter(
        visit_date=day, home_hospitalization_id__in=hospitalization_ids
    )
    return {v.home_hospitalization_id: v for v in visits}


def busy_gp_ids_on(day, gp_ids):
    return set(Visit.objects.filter(visit_date=day, designated_gp_id__in=gp_ids).values_list("designated_gp_id", flat=True))


def create(hospitalization, director, gp, visit_date, scheduled_at):
    return Visit.objects.create(
        home_hospitalization=hospitalization,
        designating_director=director,
        designated_gp=gp,
        visit_date=visit_date,
        scheduled_at=scheduled_at,
    )


def pending_for_gp(gp_id, ci=None):
    """HU-09: visitas del médico sin evolución, de internaciones activas, por hora."""
    visits = (
        Visit.objects.select_related("home_hospitalization__consultation__patient")
        .filter(designated_gp_id=gp_id, evolution__isnull=True, home_hospitalization__state="active")
        .order_by("scheduled_at", "id")
    )
    if ci:
        visits = visits.filter(home_hospitalization__consultation__patient__id_card__startswith=ci)
    return visits
