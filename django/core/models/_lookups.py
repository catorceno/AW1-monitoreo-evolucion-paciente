from django.db.models import CharField
from django.db.models.functions import Length

# Permite escribir id_card__length__range=(7, 8) en los CHECK
CharField.register_lookup(Length)
