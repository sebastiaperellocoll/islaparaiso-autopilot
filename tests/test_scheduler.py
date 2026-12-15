from datetime import date, datetime
from zoneinfo import ZoneInfo

from islaparaiso.content import load_posts
from islaparaiso.scheduler import next_post, open_slot, project_calendar, upcoming_slot

MAD = ZoneInfo("Europe/Madrid")
ESTATICA = ("imagen", "carrusel")


def test_franja_abierta_en_invierno_y_verano(settings):
    sch = settings.schedule
    slot = open_slot(datetime(2027, 1, 11, 14, 7, tzinfo=MAD), sch)
    assert slot and slot.key == "2027-01-11T14:00"
    assert open_slot(datetime(2027, 1, 11, 12, 0, tzinfo=MAD), sch) is None
    # en verano sigue siendo a las 14:00 de Mallorca
    slot = open_slot(datetime(2027, 6, 14, 12, 7, tzinfo=ZoneInfo("UTC")), sch)
    assert slot and slot.key == "2027-06-14T14:00"
    # si GitHub lanza tarde el publicador, la franja sigue abierta 3 horas, y después se cierra
    assert open_slot(datetime(2027, 1, 11, 16, 55, tzinfo=MAD), sch).key == "2027-01-11T14:00"
    assert open_slot(datetime(2027, 1, 11, 17, 5, tzinfo=MAD), sch) is None


def test_proxima_franja(settings):
    sch = settings.schedule
    slot = upcoming_slot(datetime(2026, 12, 17, 18, 15, tzinfo=MAD), sch, 140)
    assert slot and slot.key == "2026-12-17T20:00"
    assert upcoming_slot(datetime(2026, 12, 17, 18, 15, tzinfo=MAD), sch, 60) is None
    assert upcoming_slot(datetime(2026, 12, 17, 20, 5, tzinfo=MAD), sch, 140) is None
    # día de pausa: no hay nada que esperar
    assert upcoming_slot(datetime(2026, 12, 25, 12, 30, tzinfo=MAD), sch, 140) is None
    assert open_slot(datetime(2026, 12, 25, 14, 10, tzinfo=MAD), sch) is None


def test_no_coincide_con_te_cubrimos(settings):
    """La otra cuenta publica a las 13:30, 20:30 y 11:00: aquí, media hora de diferencia."""
    horas = {f["hora"] for f in settings.schedule["franjas"]}
    assert not horas & {"13:30", "20:30", "11:00"}


def test_la_presentacion_sale_antes_que_las_de_temporada(settings):
    posts = load_posts(settings.content_file)
    dia = date(2026, 12, 21)   # la ventana de Navidad ya está abierta
    assert next_post(posts, set(), dia, ESTATICA).id == "hola-isla-paraiso"
    assert next_post(posts, {"hola-isla-paraiso"}, dia, ESTATICA).id == "feliz-navidad"
    assert next_post(posts, set(), dia, ("reel",)).id == "reel-hola-mallorca"


def test_el_calendario_coloca_cada_pieza_una_vez(settings):
    posts = load_posts(settings.content_file)
    cal = project_calendar(posts, set(), date(2026, 12, 17), settings.schedule, days=200)
    ids = [p.id for _, p in cal]
    assert len(ids) == len(set(ids)) == len([p for p in posts if not p.borrador])


def test_estaticas_y_videos_se_alternan(settings):
    posts = load_posts(settings.content_file)
    cal = project_calendar(posts, set(), date(2027, 1, 11), settings.schedule, days=35)
    tipos = [p.formato == "reel" for _, p in cal]
    assert all(a != b for a, b in zip(tipos, tipos[1:]))


def test_los_borradores_nunca_se_programan(settings):
    posts = load_posts(settings.content_file)
    dia = date(2027, 1, 11)
    primera = next_post(posts, set(), dia, ESTATICA)
    primera.borrador = True
    assert next_post(posts, set(), dia, ESTATICA).id != primera.id
    assert primera.id not in {p.id for _, p in project_calendar(posts, set(), dia, settings.schedule, days=200)}
