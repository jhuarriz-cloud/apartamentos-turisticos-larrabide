"""Guarda los próximos eventos de Navarra Arena en data/navarra_arena.json.

La página /pamplona/eventos/ los muestra desde ese fichero. Si la web falla o
cambia de formato, el fichero anterior se queda como estaba.
"""

import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

AGENDA_URL = "https://www.navarrarena.com/es/agenda"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; AgendaLarrabide/1.0; "
                  "+https://apartamentosturisticoslarrabide.es/)"
}

OUTPUT_FILE = Path("data/navarra_arena.json")


def descargar(url, intentos=3):
    for intento in range(1, intentos + 1):
        try:
            r = requests.get(url, headers=HEADERS, timeout=40)
            r.raise_for_status()
            return r.text
        except requests.RequestException as e:
            print(f"Intento {intento}/{intentos} fallido: {e}")
            if intento == intentos:
                raise
            time.sleep(15 * intento)


def texto(nodo):
    return nodo.get_text(" ", strip=True) if nodo else ""


def leer_eventos(html):
    soup = BeautifulSoup(html, "html.parser")
    eventos = {}

    for ficha in soup.select("div.titular"):
        enlace = ficha.find("a", href=re.compile(r"/agenda/\d{4}-\d{2}-\d{2}/"))
        if not enlace:
            continue

        inicio = re.search(r"/agenda/(\d{4}-\d{2}-\d{2})/", enlace["href"]).group(1)
        fecha = " ".join(texto(f) for f in ficha.select(".fecha"))
        fechas = [f"{a}-{m}-{d}" for d, m, a in re.findall(r"(\d{2})\.(\d{2})\.(\d{4})", fecha)]
        hora = re.search(r"\d{1,2}:\d{2}", texto(ficha.select_one(".hora")))
        titulo = texto(enlace.select_one(".titulo"))

        if not titulo:
            continue

        url = urljoin(AGENDA_URL, enlace["href"])
        eventos[url] = {
            "titulo": titulo,
            "subtitulo": texto(enlace.select_one(".subtitulo")),
            "inicio": min([inicio] + fechas),
            "fin": max([inicio] + fechas),
            "hora": hora.group(0) if hora else "",
            "url": url,
        }
        print(f"- {fecha!r} {texto(ficha.select_one('.hora'))!r} {titulo}")

    return sorted(eventos.values(), key=lambda e: (e["inicio"], e["titulo"]))


def main():
    eventos = leer_eventos(descargar(AGENDA_URL))

    if not eventos:
        sys.exit("No se han encontrado eventos: puede que la web haya cambiado.")

    nuevo = json.dumps(eventos, ensure_ascii=False, indent=2) + "\n"
    anterior = OUTPUT_FILE.read_text(encoding="utf-8") if OUTPUT_FILE.exists() else ""

    print(f"Eventos de Navarra Arena: {len(eventos)}")
    if nuevo == anterior:
        print("No había cambios que guardar.")
        return

    OUTPUT_FILE.parent.mkdir(exist_ok=True)
    OUTPUT_FILE.write_text(nuevo, encoding="utf-8")
    print("Se ha actualizado la agenda de Navarra Arena.")


if __name__ == "__main__":
    main()
