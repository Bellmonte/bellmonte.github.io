"""Gera a página estática em site/ a partir de conteudo/, modelos/ e estatico/.

uv run gerar.py            confere o conteúdo e gera o site
uv run gerar.py --validar  só confere o conteúdo
uv run gerar.py --servir   gera e abre um servidor local
uv run gerar.py --feedbacks  gera com os feedbacks aprovados na planilha
"""

import argparse
import re
import shutil
import struct
import sys
import tomllib
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup, escape

from feedbacks import FeedbackIndisponivel, ler_aprovados
from validacao import FRENTE, TIPOS, validar

RAIZ = Path(__file__).parent
SITE = RAIZ / "site"
PUBLICACOES_NA_PAGINA = 5
SECOES = {
    "projetos": "Projetos",
    "trajetoria": "Trajetória",
    "formacao": "Formação",
    "publicacoes": "Publicações",
    "feedbacks": "Feedbacks",
}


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


def organizar(conteudo: dict, feedbacks: list[dict] = ()) -> dict:
    """Ordena, corta e tira o que está invisível. O modelo só desenha."""

    def itens(arquivo: str) -> list[dict]:
        chave, campos = TIPOS[arquivo]
        completos = [dict.fromkeys(campos) | item for item in conteudo[arquivo].get(chave, [])]
        return [i for i in completos if i.get("visivel", True)]

    projetos = sorted(itens("projetos"), key=lambda p: p["ordem"])
    publicacoes = sorted(itens("publicacoes"), key=lambda p: p["publicado_em"], reverse=True)
    formacao = itens("formacao")
    codigo = conteudo["pagina"]["codigo"]
    codigo = codigo | {"frente": [dict.fromkeys(FRENTE) | f for f in codigo["frente"]]}
    dados = {
        "pagina": {"envio_de_feedback": None} | conteudo["pagina"] | {"codigo": codigo},
        "projetos": projetos,
        "fases": sorted(itens("trajetoria"), key=lambda f: f["inicio"], reverse=True),
        "destaques": [f for f in formacao if f["destaque"]],
        "cursos": [f for f in formacao if not f["destaque"]],
        "publicacoes": publicacoes[:PUBLICACOES_NA_PAGINA],
        "feedbacks": feedbacks,
    }
    cheias = {"projetos": projetos, "trajetoria": dados["fases"], "formacao": formacao}
    cheias |= {"publicacoes": publicacoes, "feedbacks": feedbacks}
    return dados | {"menu": [(id_, nome) for id_, nome in SECOES.items() if cheias[id_]]}


def texto_rico(texto: str) -> Markup:
    """**negrito** e [link](#id), com o resto do texto escapado."""
    html = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", str(escape(texto)))
    return Markup(re.sub(r"\[(.+?)\]\((#[a-z0-9-]+)\)", r'<a href="\2">\1</a>', html))


def traco_do_icone(nome: str) -> str:
    svg = (RAIZ / "estatico" / "icones" / nome).read_text(encoding="utf-8")
    return re.search(r'<path d="([^"]+)"', svg).group(1)


def tamanho_da_imagem(nome: str) -> tuple[int, int]:
    """Largura e altura de um JPEG, para a página não pular enquanto a imagem carrega."""
    dados = (RAIZ / "estatico" / "img" / nome).read_bytes()
    posicao = 2
    while posicao < len(dados):
        marca, tamanho = struct.unpack(">HH", dados[posicao : posicao + 4])
        if 0xFFC0 <= marca <= 0xFFC2:
            altura, largura = struct.unpack(">HH", dados[posicao + 5 : posicao + 9])
            return largura, altura
        posicao += 2 + tamanho
    raise ConteudoInvalido(f"estatico/img/{nome}: não consegui ler o tamanho, use um JPEG")


def criar_ambiente() -> Environment:
    ambiente = Environment(
        loader=FileSystemLoader(RAIZ / "modelos"),
        autoescape=True,
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    ambiente.filters |= {"texto_rico": texto_rico, "tamanho": tamanho_da_imagem, "traco": traco_do_icone}
    return ambiente


def montar_html(conteudo: dict, modelo: str = "pagina", feedbacks: list[dict] = ()) -> str:
    return criar_ambiente().get_template(f"{modelo}.html.j2").render(**organizar(conteudo, feedbacks))


def gerar(destino: Path = SITE, com_feedbacks: bool = False) -> Path:
    conteudo = ler_conteudo()
    conferir(conteudo)
    envio = conteudo["pagina"].get("envio_de_feedback")
    feedbacks = ler_aprovados(envio) if com_feedbacks and envio else []
    paginas = {"index": montar_html(conteudo, feedbacks=feedbacks), "404": montar_html(conteudo, "404")}
    if destino.exists():
        shutil.rmtree(destino)
    shutil.copytree(RAIZ / "estatico", destino) if (RAIZ / "estatico").exists() else destino.mkdir(parents=True)
    for nome, html in paginas.items():
        (destino / f"{nome}.html").write_text(html, encoding="utf-8", newline="\n")
    return destino / "index.html"


class Servidor(ThreadingHTTPServer):
    # no Windows, reaproveitar o endereço deixa dois servidores na mesma porta sem avisar
    allow_reuse_address = sys.platform != "win32"
    allow_reuse_port = False


def servir(porta: int) -> None:
    try:
        servidor = Servidor(("127.0.0.1", porta), partial(SimpleHTTPRequestHandler, directory=SITE))
    except OSError:
        sys.exit(f"A porta {porta} está ocupada. Escolha outra, por exemplo: --porta {porta + 1}")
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
    opcoes.add_argument("--feedbacks", action="store_true", help="inclui os feedbacks aprovados na planilha")
    opcoes.add_argument("--porta", type=int, default=8000)
    escolha = opcoes.parse_args()
    try:
        if escolha.validar:
            conferir(ler_conteudo())
            print("Conteúdo sem erro.")
            return
        print(f"Gerado: {gerar(com_feedbacks=escolha.feedbacks).relative_to(RAIZ)}")
    except ConteudoInvalido as erros:
        sys.exit(f"Nada foi gerado. Corrija:\n{erros}")
    except FeedbackIndisponivel as motivo:
        sys.exit(f"Nada foi gerado: {motivo}.")
    if escolha.servir:
        servir(escolha.porta)


if __name__ == "__main__":
    main()
