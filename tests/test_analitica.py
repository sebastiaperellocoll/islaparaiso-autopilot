import json
from datetime import datetime, timedelta, timezone

import pytest

from islaparaiso import analitica
from islaparaiso.instagram import InstagramClient, InstagramError

AHORA = datetime(2026, 12, 20, 22, 41, tzinfo=timezone.utc)


class Resp:
    def __init__(self, status, data):
        self.status_code = status
        self._data = data
        self.text = str(data)

    def json(self):
        return self._data


def error(code, msg):
    return Resp(400, {"error": {"message": msg, "code": code}})


class Graph:
    """Simula graph.facebook.com: cuenta, publicaciones, estadísticas y Business Discovery."""

    def __init__(self, permiso_insights=True, permiso_bd=True):
        self.permiso_insights = permiso_insights
        self.permiso_bd = permiso_bd
        self.calls = []

    def post(self, url, data=None, timeout=None):
        raise AssertionError("medir no publica nada")

    def get(self, url, params=None, timeout=None):
        self.calls.append((url, dict(params)))
        f = params.get("fields", "")
        if url.endswith("/1784") and f.startswith("username,followers_count"):
            return Resp(200, {"username": "islaparaiso.properties", "followers_count": 512, "follows_count": 80,
                              "media_count": 9})
        if url.endswith("/1784/insights"):
            metricas = params["metric"].split(",")
            if not self.permiso_insights:
                return error(10, "Application does not have permission for this action")
            if "views" in metricas and len(metricas) > 1:
                return error(100, "metric[1] must be one of the following values: reach, profile_views")
            if metricas == ["views"]:
                return error(100, "views no está")
            return Resp(200, {"data": [{"name": m, "total_value": {"value": 10}} for m in metricas]})
        if url.endswith("/1784/media"):
            return Resp(200, {"data": [
                {"id": "M1", "caption": "Reel: 3 errores al vender", "media_type": "VIDEO", "media_product_type": "REELS",
                 "timestamp": "2026-12-17T19:00:05+0000", "permalink": "https://www.instagram.com/reel/a/",
                 "like_count": 30, "comments_count": 4},
                {"id": "M2", "caption": "Documentos para vender", "media_type": "CAROUSEL_ALBUM",
                 "media_product_type": "FEED", "timestamp": "2026-12-18T13:00:05+0000",
                 "permalink": "https://www.instagram.com/p/b/", "like_count": 12, "comments_count": 1},
                {"id": "M3", "caption": "Antigua", "media_type": "IMAGE", "media_product_type": "FEED",
                 "timestamp": "2025-01-01T10:00:00+0000", "like_count": 1, "comments_count": 0},
            ]})
        if url.endswith("/insights"):   # de una publicación
            if not self.permiso_insights:
                return error(10, "Application does not have permission for this action")
            metricas = params["metric"].split(",")
            if "profile_visits" in metricas and url.endswith("/M2/insights") and len(metricas) > 1:
                return error(100, "The Media Insights API does not support the profile_visits metric for carousel")
            if metricas == ["profile_visits"]:
                return error(100, "no")
            return Resp(200, {"data": [{"name": m, "values": [{"value": 7}]} for m in metricas]})
        if "business_discovery" in f:
            if not self.permiso_bd:
                return error(10, "Application does not have permission for this action")
            usuario = f.split("username(")[1].split(")")[0]
            if usuario == "noexiste":
                return error(110, "Cannot find User")
            if "view_count" in f:
                return error(100, "view_count no disponible")
            return Resp(200, {"business_discovery": {
                "username": usuario, "name": usuario.title(), "followers_count": 20000, "media_count": 900,
                "media": {"data": [
                    {"id": f"{usuario}1", "caption": "¿Quieres vender tu casa? Te hacemos una valoración gratuita",
                     "media_type": "VIDEO", "media_product_type": "REELS", "timestamp": "2026-12-15T10:00:00+0000",
                     "like_count": 300, "comments_count": 20},
                    {"id": f"{usuario}2", "caption": "Villa for sale · 4 bedrooms · 2.500.000 €", "media_type": "CAROUSEL_ALBUM",
                     "media_product_type": "FEED", "timestamp": "2026-12-14T10:00:00+0000",
                     "like_count": 100, "comments_count": 2},
                    {"id": f"{usuario}3", "caption": "Atardecer en Sóller", "media_type": "IMAGE",
                     "media_product_type": "FEED", "timestamp": "2026-12-12T10:00:00+0000",
                     "like_count": 150, "comments_count": 5},
                ]}}})
        return error(100, f"no simulado: {url} {f}")


def cliente(graph):
    return InstagramClient("1784", "EAATOKEN", host="graph.facebook.com", session=graph, sleep=lambda s: None)


def test_historial_cifrado_y_solo_con_el_secreto(tmp_path):
    datos = analitica.vacio()
    datos["cuenta"]["historial"].append({"fecha": "2026-12-20", "seguidores": 512})
    path = analitica.guardar(tmp_path, "SECRETO", datos, AHORA)
    texto = path.read_text()
    assert "512" not in texto and "seguidores" not in texto
    assert analitica.cargar(tmp_path, "SECRETO")["cuenta"]["historial"][0]["seguidores"] == 512
    otro = analitica.cargar(tmp_path, "OTRO")
    assert otro["cuenta"]["historial"] == [] and otro["avisos"]


def test_copia_para_una_clave_de_un_solo_uso():
    privada, publica = analitica.nueva_clave()
    bloque = analitica.copia_cifrada({"hola": "mundo", "n": 3}, publica)
    # tal como sale en el registro de GitHub: trabajo, paso, hora y la línea
    registro = "\n".join(f"medir\tMedir\t2026-12-20T22:41:0{i % 10}.1234567Z {linea}"
                         for i, linea in enumerate(["Medido: 2 publicaciones", *bloque.splitlines(), "fin"]))
    assert analitica.abrir_copia(registro, privada) == {"hola": "mundo", "n": 3}
    otra_privada, _ = analitica.nueva_clave()
    with pytest.raises(Exception):
        analitica.abrir_copia(registro, otra_privada)
    with pytest.raises(ValueError):
        analitica.copia_cifrada({}, "no es una clave")


def test_lista_de_referencias_cifrada_para_el_flujo(tmp_path):
    assert analitica.cargar_referencias(tmp_path, "SECRETO") == []
    with pytest.raises(FileNotFoundError):
        analitica.cifrar_referencias(tmp_path, {"cuentas": [{"usuario": "uno"}]})
    assert analitica.escribir_clave_publica(tmp_path, "SECRETO")
    assert not analitica.escribir_clave_publica(tmp_path, "SECRETO")
    path, n = analitica.cifrar_referencias(tmp_path, {"cuentas": [
        {"usuario": "@Agencia.Uno", "grupo": "local"}, {"usuario": "agencia_dos", "grupo": "grande"}]})
    assert n == 2 and "agencia" not in path.read_text().lower()
    assert [c["usuario"] for c in analitica.cargar_referencias(tmp_path, "SECRETO")] == ["agencia.uno", "agencia_dos"]
    with pytest.raises(Exception):
        analitica.cargar_referencias(tmp_path, "OTRO")
    with pytest.raises(ValueError):
        analitica.validar_referencias({"cuentas": [{"usuario": "mal usuario"}]})
    with pytest.raises(ValueError):
        analitica.validar_referencias({"cuentas": [{"usuario": "a"}, {"usuario": "A"}]})


def test_medir_cuenta_publicaciones_y_referencias(tmp_path):
    analitica.escribir_clave_publica(tmp_path, "SECRETO")
    analitica.cifrar_referencias(tmp_path, {"cuentas": [{"usuario": "agencia.uno", "grupo": "local"},
                                                        {"usuario": "noexiste", "grupo": "local"}]})
    graph = Graph()
    datos = analitica.vacio()
    resumen = analitica.medir(cliente(graph), datos, tmp_path, {"M1": "reel-tres-errores-vender"}, "SECRETO",
                              "auto", AHORA)
    # el resumen va al registro público: sin cifras del negocio ni nombres de cuentas
    assert "512" not in resumen and "agencia" not in resumen and "20000" not in resumen
    assert "1 de 2 cuentas de referencia" in resumen
    fila = datos["cuenta"]["historial"][-1]
    assert fila["seguidores"] == 512 and fila["reach"] == 10 and "views" not in fila
    assert set(datos["propias"]) == {"M1", "M2"}            # la de 2025 queda fuera
    assert datos["propias"]["M1"]["post_id"] == "reel-tres-errores-vender"
    assert datos["propias"]["M1"]["metricas"]["ig_reels_avg_watch_time"] == 7
    assert "profile_visits" not in datos["propias"]["M2"]["metricas"]
    assert datos["propias"]["M2"]["metricas"]["reach"] == 7
    ref = datos["referencias"]["agencia.uno"]
    assert ref["historial"][-1]["seguidores"] == 20000 and len(ref["media"]) == 3
    assert "error" in datos["referencias"]["noexiste"]
    assert datos["lista_referencias"][0]["usuario"] == "agencia.uno"
    # la semana siguiente no toca repetir las referencias…
    n = len(graph.calls)
    analitica.medir(cliente(graph), datos, tmp_path, {}, "SECRETO", "auto", AHORA + timedelta(days=1))
    assert not any("business_discovery" in c[1].get("fields", "") for c in graph.calls[n:])
    # …salvo que se pida
    analitica.medir(cliente(graph), datos, tmp_path, {}, "SECRETO", "si", AHORA + timedelta(days=1))
    assert any("business_discovery" in c[1].get("fields", "") for c in graph.calls[n:])


def test_medir_sin_permiso_de_estadisticas(tmp_path):
    graph = Graph(permiso_insights=False, permiso_bd=False)
    datos = analitica.vacio()
    analitica.medir(cliente(graph), datos, tmp_path, {}, "SECRETO", "auto", AHORA)
    assert datos["propias"]["M1"]["me_gusta"] == 30 and "metricas" not in datos["propias"]["M1"]
    assert any("instagram_manage_insights" in a for a in datos["avisos"])
    # solo se intenta una vez por publicación: sin permiso no se insiste
    assert sum(1 for c in graph.calls if c[0].endswith("/M2/insights")) == 0


def test_clase_de_publicacion():
    assert analitica.clase("¿Cuánto vale tu casa? Valoración gratuita") == "captación"
    assert analitica.clase("Thinking of selling your home in Mallorca?") == "captación"
    assert analitica.clase("Sie möchten Ihre Immobilie verkaufen?") == "captación"
    assert analitica.clase("Finca for sale in Pollença · 3 bedrooms · 1.250.000 €") == "anuncio"
    assert analitica.clase("Se vende piso en Inca, 3 habitaciones") == "anuncio"
    assert analitica.clase("Los mercados de Mallorca, día a día") == "otros"


def test_informe_privado(tmp_path):
    analitica.escribir_clave_publica(tmp_path, "S")
    analitica.cifrar_referencias(tmp_path, {"cuentas": [{"usuario": "agencia.uno", "grupo": "local"}]})
    datos = analitica.vacio()
    analitica.medir(cliente(Graph()), datos, tmp_path, {"M1": "reel-tres-errores-vender"}, "S", "auto", AHORA)
    texto = analitica.informe(datos, {"reel-tres-errores-vender": {"tema": "vender", "texto": {"gancho": "3 errores"}}},
                              AHORA + timedelta(hours=2))
    assert "reel-tres-errores-vender" in texto and "agencia.uno" in texto and "CAPTACIÓN" in texto
    json.dumps(analitica.resumen_referencias(datos, AHORA))   # se puede guardar tal cual


def test_el_token_no_sale_en_los_errores_de_red():
    import requests

    class SinRed:
        def get(self, url, params=None, timeout=None):
            raise requests.ConnectionError(f"Max retries exceeded with url: /v25.0/1784?fields=x&access_token={params['access_token']}")

    c = InstagramClient("1784", "EAASECRETO123", host="graph.facebook.com", session=SinRed(), sleep=lambda s: None)
    with pytest.raises(InstagramError) as exc:
        c.account_basic()
    assert "EAASECRETO123" not in str(exc.value) and "access_token=***" in str(exc.value)
    assert exc.value.__cause__ is None and exc.value.__suppress_context__


def test_cli_medir_sin_token(project, capsys, monkeypatch):
    from islaparaiso.__main__ import main

    monkeypatch.delenv("IG_ACCESS_TOKEN", raising=False)
    assert main(["--root", str(project), "medir"]) == 0
    assert "no se mide nada" in capsys.readouterr().out
    assert not (project / "state" / "analitica.enc").exists()


def test_cli_no_deja_datos_sin_cifrar_en_el_repositorio(project, capsys):
    from islaparaiso.__main__ import main

    (project / "lista.yaml").write_text("cuentas: [{usuario: uno}]\n")
    assert main(["--root", str(project), "referencias-cifrar", "--desde", str(project / "lista.yaml")]) == 1
    assert main(["--root", str(project), "analitica-descargar", "--salida", str(project / "a.json")]) == 1
    assert "fuera del repositorio" in capsys.readouterr().out
