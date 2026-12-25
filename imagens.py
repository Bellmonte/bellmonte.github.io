"""Redesenha a prévia do link e o ícone da aba. Rode quando mudar nome, cargo ou foto.

uv run imagens.py
"""

import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

from gerar import RAIZ, criar_ambiente, gerar, ler_conteudo

DESTINO = RAIZ / "estatico" / "img"
IMAGENS = [
    ("previa", (1200, 630), 1, {"path": DESTINO / "previa.jpg", "type": "jpeg", "quality": 88}),
    ("icone", (180, 180), 1, {"path": DESTINO / "icone-180.png"}),
    ("icone", (180, 180), 48 / 180, {"path": DESTINO / "icone-48.png"}),
]


def main() -> None:
    ambiente, conteudo = criar_ambiente(), ler_conteudo()
    with tempfile.TemporaryDirectory() as pasta, sync_playwright() as p:
        site = gerar(Path(pasta) / "site").parent
        navegador = p.chromium.launch()
        for modelo, (largura, altura), escala, saida in IMAGENS:
            arquivo = site / f"{modelo}.html"
            arquivo.write_text(ambiente.get_template(f"imagens/{modelo}.html.j2").render(**conteudo), encoding="utf-8")
            pagina = navegador.new_page(viewport={"width": largura, "height": altura}, device_scale_factor=escala)
            pagina.goto(arquivo.as_uri())
            pagina.evaluate("document.fonts.ready")
            pagina.screenshot(**saida)
            print(saida["path"].relative_to(RAIZ))
        navegador.close()


if __name__ == "__main__":
    main()
