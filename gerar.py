"""Gera a página estática em site/ a partir de conteudo/, modelos/ e estatico/.

uv run gerar.py            gera o site
uv run gerar.py --servir   gera e abre um servidor local
"""

import argparse
import shutil
import tomllib
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

RAIZ = Path(__file__).parent
SITE = RAIZ / "site"


def ler_conteudo(pasta: Path = RAIZ / "conteudo") -> dict:
    return {a.stem: tomllib.loads(a.read_text(encoding="utf-8")) for a in sorted(pasta.glob("*.toml"))}


def montar_html(conteudo: dict) -> str:
    ambiente = Environment(
        loader=FileSystemLoader(RAIZ / "modelos"),
        autoescape=True,
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    return ambiente.get_template("pagina.html.j2").render(**conteudo)


def gerar(destino: Path = SITE) -> Path:
    html = montar_html(ler_conteudo())
    if destino.exists():
        shutil.rmtree(destino)
    shutil.copytree(RAIZ / "estatico", destino) if (RAIZ / "estatico").exists() else destino.mkdir(parents=True)
    pagina = destino / "index.html"
    pagina.write_text(html, encoding="utf-8", newline="\n")
    return pagina


def servir(porta: int) -> None:
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), partial(SimpleHTTPRequestHandler, directory=SITE))
    print(f"Página em http://127.0.0.1:{porta}. Ctrl+C para sair.")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("Servidor encerrado.")


def main() -> None:
    opcoes = argparse.ArgumentParser(description="Gera a página do portfólio.")
    opcoes.add_argument("--servir", action="store_true", help="abre um servidor local depois de gerar")
    opcoes.add_argument("--porta", type=int, default=8000)
    escolha = opcoes.parse_args()
    print(f"Gerado: {gerar().relative_to(RAIZ)}")
    if escolha.servir:
        servir(escolha.porta)


if __name__ == "__main__":
    main()
