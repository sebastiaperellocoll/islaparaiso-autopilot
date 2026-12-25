from datetime import datetime
from zoneinfo import ZoneInfo

from islaparaiso.instagram import PublishResult
from islaparaiso.publisher import publish_due, publish_now, wait_for_slot
from islaparaiso.state import State

MAD = ZoneInfo("Europe/Madrid")
LUNES = datetime(2026, 12, 21, 14, 7, tzinfo=MAD)


class Head:
    def __init__(self, status=200):
        self.status = status

    def head(self, url, timeout=None, allow_redirects=True):
        class R:
            status_code = self.status
        return R()


class FakeClient:
    def __init__(self):
        self.published = []

    def publish_carousel(self, urls, caption):
        self.published.append(("carrusel", urls, caption))
        return PublishResult("M1", "https://www.instagram.com/p/1/", "C1")

    def publish_image(self, url, caption):
        self.published.append(("imagen", [url], caption))
        return PublishResult("M2", "https://www.instagram.com/p/2/", "C2")

    def publish_reel(self, url, caption, cover=None, audio_id=None):
        self.published.append(("reel", [url], caption))
        return PublishResult("M3", "https://www.instagram.com/p/3/", "C3")


def test_publica_una_vez_por_franja(settings):
    fc = FakeClient()
    out = publish_due(settings, LUNES, client=fc, http=Head())
    assert out.status == "published" and out.post_id == "hola-isla-paraiso"
    tipo, urls, _ = fc.published[0]
    assert tipo == "carrusel" and urls[0] == "https://media.example.org/media/hola-isla-paraiso/01.jpg" and len(urls) == 4
    again = publish_due(settings, LUNES.replace(minute=59), client=fc, http=Head())
    assert again.status == "idle" and len(fc.published) == 1
    assert State.load(settings.state_file).is_published("hola-isla-paraiso")


def test_fuera_de_franja_no_hace_nada(settings):
    assert publish_due(settings, LUNES.replace(hour=9), client=FakeClient(), http=Head()).status == "idle"


def test_el_sabado_sale_un_video(settings):
    fc = FakeClient()
    out = publish_due(settings, datetime(2026, 12, 19, 11, 37, tzinfo=MAD), client=fc, http=Head())
    assert out.status == "published" and fc.published[0][0] == "reel" and fc.published[0][1][0].endswith("/reel.mp4")


class HeadSinPieza(Head):
    """La web responde, pero falta esta pieza."""

    def head(self, url, timeout=None, allow_redirects=True):
        self.status = 404 if "/media/" in url else 200
        return super().head(url, timeout, allow_redirects)


def test_si_falta_la_pieza_en_la_web_avisa_y_lo_reintenta(settings):
    out = publish_due(settings, LUNES, client=FakeClient(), http=HeadSinPieza())
    assert out.status == "error" and "desplegada" in out.message
    st = State.load(settings.state_file)
    assert st.recent_failures("hola-isla-paraiso") == 1 and not st.published


def test_los_fallos_de_configuracion_no_gastan_piezas(settings, monkeypatch):
    """Web sin desplegar, token de otra cuenta o caducado: se avisa, pero la pieza sigue siendo la siguiente."""
    import islaparaiso.publisher as pub
    from islaparaiso.instagram import InstagramError

    out = publish_due(settings, LUNES, client=FakeClient(), http=Head(404))
    assert out.status == "error" and "no responde" in out.message

    def otra(_settings):
        raise InstagramError("Este token es de @tecubrimosseguros")

    monkeypatch.setattr(pub, "make_client", otra)
    out = publish_due(settings, LUNES, http=Head())
    assert out.status == "error" and "tecubrimosseguros" in out.message

    class Caducado(FakeClient):
        def publish_carousel(self, urls, caption):
            raise InstagramError("token", code=190)

    for _ in range(4):
        assert publish_due(settings, LUNES, client=Caducado(), http=Head()).status == "error"
    assert State.load(settings.state_file).recent_failures("hola-isla-paraiso") == 0
    assert publish_due(settings, LUNES, client=FakeClient(), http=Head()).post_id == "hola-isla-paraiso"


def test_la_simulacion_no_toca_el_registro(settings):
    out = publish_now(settings, "impuesto-compra-baleares", dry_run=True)
    assert out.status == "dry-run" and "24.000 €" in out.message
    assert not settings.state_file.exists()


def test_espera_solo_antes_de_una_franja_sin_cubrir(settings):
    now = datetime(2026, 12, 17, 18, 15, tzinfo=MAD)
    seconds, slot = wait_for_slot(settings, now=now, max_minutes=140)
    assert slot.key == "2026-12-17T20:00" and seconds == 105 * 60
    assert wait_for_slot(settings, now=now, max_minutes=60) is None
    assert wait_for_slot(settings, now=LUNES) is None   # ya hay franja abierta: se publica
    st = State.load(settings.state_file)
    st.record("reel-hola-mallorca", "2026-12-17T20:00", "M1", None, "reel", now)
    st.save()
    assert wait_for_slot(settings, now=now, max_minutes=140) is None


def test_el_dia_de_reyes_sale_la_de_reyes(settings):
    fc = FakeClient()
    out = publish_due(settings, datetime(2027, 1, 6, 10, 37, tzinfo=MAD), client=fc, http=Head())
    assert out.status == "published" and out.post_id == "reyes-2027" and fc.published[0][0] == "imagen"
    assert State.load(settings.state_file).slot_done("2027-01-06T10:30+reyes-2027")
    # a la hora de la estática de los miércoles no sale nada más ese día
    assert publish_due(settings, datetime(2027, 1, 6, 14, 7, tzinfo=MAD), client=fc, http=Head()).status == "idle"
    # el publicador que llega antes de las 10:30 espera a su hora
    espera = wait_for_slot(settings, datetime(2027, 1, 6, 9, 7, tzinfo=MAD))
    assert espera is None   # ya está publicada


def test_espera_a_la_hora_del_dia_senalado(settings):
    espera = wait_for_slot(settings, datetime(2027, 5, 2, 9, 7, tzinfo=MAD))
    assert espera and espera[1].post_id == "dia-de-la-madre-2027" and round(espera[0] / 60) == 83
