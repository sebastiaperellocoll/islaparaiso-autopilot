"""Abre Chromium con Playwright (o el Chrome del sistema, si el de Playwright no está instalado)."""
from __future__ import annotations

import os
import shutil


def abrir(pw):
    ruta = os.environ.get("CHROME_PATH")
    if ruta:
        return pw.chromium.launch(executable_path=ruta)
    try:
        return pw.chromium.launch()
    except Exception:
        ruta = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
        if not ruta:
            raise
        return pw.chromium.launch(executable_path=ruta)
