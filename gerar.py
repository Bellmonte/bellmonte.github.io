"""Gera a página estática em site/ a partir de conteudo/, modelos/ e estatico/.

uv run gerar.py            confere o conteúdo e gera o site
uv run gerar.py --validar  só confere o conteúdo
uv run gerar.py --servir   gera e abre um servidor local
"""

import argparse
import shutil
import sys
import tomllib
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from validacao import validar

RAIZ = Path(__file__).parent
SITE = RAIZ / "site"
PUBLICACOES_NA_PAGINA = 5


class ConteudoInvalido(Exception):
    """Leva a lista de erros, um por linha."""


def ler_conteudo(pasta: Path = RAIZ / "conteudo") -> dict:
    conteudo = {}
    for arquivo in sorted(pasta.glob("*.toml")):
        try:
            conteudo[arquivo.stem] = tomllib.loads(arquivo.read_text(encoding="utf-8"))
        except (tomllib.TOMLDecodeError, UnicodeDecodeError) as erro:
            raise ConteudoInvalido(f"conteudo/{arquivo.name}: não consegui ler o arquivo ({erro})") from erro
    return conteudo


def conferir(conteudo: dict) -> None:
    if erros := validar(conteudo, RAIZ):
        raise ConteudoInvalido("\n".join(erros))


def organizar(conteudo: dict) -> dict:
    """Ordena, corta e tira o que está invisível. O modelo só desenha."""
    projetos = [p for p in conteudo["projetos"].get("projeto", []) if p["visivel"]]
    publicacoes = [p for p in conteudo["publicacoes"].get("publicacao", []) if p["visivel"]]
    return {
        "pagina": conteudo["pagina"],
        "projetos": sorted(projetos, key=lambda p: p["ordem"]),
        "fases": sorted(conteudo["trajetoria"].get("fase", []), key=lambda f: f["inicio"], reverse=True),
        "formacao": conteudo["formacao"].get("formacao", []),
        "publicacoes": sorted(publicacoes, key=lambda p: p["publicado_em"], reverse=True)[:PUBLICACOES_NA_PAGINA],
    }


def montar_html(conteudo: dict) -> str:
    ambiente = Environment(
        loader=FileSystemLoader(RAIZ / "modelos"),
        autoescape=True,
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    return ambiente.get_template("pagina.html.j2").render(**organizar(conteudo))


def gerar(destino: Path = SITE) -> Path:
    conteudo = ler_conteudo()
    conferir(conteudo)
    html = montar_html(conteudo)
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
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    opcoes = argparse.ArgumentParser(description="Gera a página do portfólio.")
    opcoes.add_argument("--servir", action="store_true", help="abre um servidor local depois de gerar")
    opcoes.add_argument("--validar", action="store_true", help="só confere o conteúdo")
    opcoes.add_argument("--porta", type=int, default=8000)
    escolha = opcoes.parse_args()
    try:
        if escolha.validar:
            conferir(ler_conteudo())
            print("Conteúdo sem erro.")
            return
        print(f"Gerado: {gerar().relative_to(RAIZ)}")
    except ConteudoInvalido as erros:
        sys.exit(f"Nada foi gerado. Corrija:\n{erros}")
    if escolha.servir:
        servir(escolha.porta)


if __name__ == "__main__":
    main()
