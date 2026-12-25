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
    cal = project_calendar(posts, set(), date(2026, 12, 17), settings.schedule, days=400)
    ids = [p.id for _, p in cal]
    assert len(ids) == len(set(ids)) == len([p for p in posts if not p.borrador])


def test_estaticas_y_videos_se_alternan(settings):
    posts = load_posts(settings.content_file)
    # del 18 de enero al 12 de febrero no hay días señalados (esos días sale solo la pieza de la fiesta)
    cal = project_calendar(posts, set(), date(2027, 1, 18), settings.schedule, days=26)
    tipos = [p.formato == "reel" for _, p in cal]
    assert len(tipos) >= 20
    assert all(a != b for a, b in zip(tipos, tipos[1:]))


def test_los_borradores_nunca_se_programan(settings):
    posts = load_posts(settings.content_file)
    dia = date(2027, 1, 11)
    primera = next_post(posts, set(), dia, ESTATICA)
    primera.borrador = True
    assert next_post(posts, set(), dia, ESTATICA).id != primera.id
    assert primera.id not in {p.id for _, p in project_calendar(posts, set(), dia, settings.schedule, days=200)}


def _pieza(pid, formato="imagen", **extra):
    from islaparaiso.content import post_from_dict

    return post_from_dict({"id": pid, "titulo": pid, "tema": "marca", "formato": formato,
                           "diapositivas": [{"plantilla": "portada", "titulo": "Hola"}],
                           "texto": {"gancho": "Hola", "cuerpo": "Hola", "en": "Hi"}, **extra})


def test_dia_senalado_sale_ese_dia_aunque_sea_domingo_o_festivo(settings):
    sch = settings.schedule
    posts = [_pieza("normal"), _pieza("reyes", el_dia="2027-01-06"), _pieza("valentin", el_dia="2027-02-14", hora="12:00")]
    # 6 de enero: está en «pausas», pero sale la de Reyes a la hora de las fiestas, y nada más
    slots = __import__("islaparaiso.scheduler", fromlist=["slots_for_day"]).slots_for_day(date(2027, 1, 6), sch, posts)
    assert [s.key for s in slots] == ["2027-01-06T10:30+reyes"]
    # domingo con hora propia
    slot = open_slot(datetime(2027, 2, 14, 12, 20, tzinfo=MAD), sch, posts)
    assert slot and slot.post_id == "valentin" and slot.key == "2027-02-14T12:00+valentin"
    # sin las piezas, el domingo y el festivo siguen sin franjas
    assert open_slot(datetime(2027, 2, 14, 12, 20, tzinfo=MAD), sch) is None
    # una vez publicada, ese día ya no tiene nada que publicar
    assert open_slot(datetime(2027, 2, 14, 12, 20, tzinfo=MAD), sch, posts, {"valentin"}) is None
    # el publicador que llega antes espera a su hora
    assert upcoming_slot(datetime(2027, 1, 6, 9, 0, tzinfo=MAD), sch, 140, posts).post_id == "reyes"


def test_un_dia_senalado_quita_las_franjas_normales_de_ese_dia(settings):
    sch = settings.schedule
    posts = [_pieza("normal"), _pieza("balears", el_dia="2027-03-01")]   # lunes: normalmente hay estática a las 14:00
    assert open_slot(datetime(2027, 3, 1, 14, 7, tzinfo=MAD), sch, posts) is None
    assert open_slot(datetime(2027, 3, 1, 10, 40, tzinfo=MAD), sch, posts).post_id == "balears"
    # la cola normal nunca coge una pieza de día señalado
    assert next_post(posts, {"normal"}, date(2027, 3, 1), ESTATICA) is None
    cal = [(s.key, p.id) for s, p in project_calendar(posts, set(), date(2027, 2, 26), sch, days=5)]
    assert ("2027-03-01T10:30+balears", "balears") in cal and cal[0] == ("2027-02-26T14:00", "normal")


def test_las_fiestas_de_la_cola_caen_en_su_dia_y_no_a_la_hora_de_te_cubrimos(settings):
    posts = load_posts(settings.content_file)
    fiestas = {p.id: p for p in posts if p.el_dia}
    assert {"reyes-2027", "dia-de-la-madre-2027", "dijous-bo-2027"} <= set(fiestas)
    horas = {p.hora or settings.schedule["hora_fiestas"] for p in fiestas.values()}
    assert not horas & {"13:30", "20:30", "11:00"}
    cal = {p.id: s for s, p in project_calendar(posts, set(), date(2026, 12, 26), settings.schedule, days=380)}
    for pid, p in fiestas.items():
        assert cal[pid].start.date().isoformat() == p.el_dia, pid
