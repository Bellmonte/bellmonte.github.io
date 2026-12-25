"""Confere o conteúdo antes de gerar a página e devolve todos os erros de uma vez."""

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

LINKEDIN = {"www.linkedin.com", "linkedin.com", "lnkd.in"}
SECOES = {"projetos", "trajetoria", "formacao", "publicacoes"}
RESERVADOS = {
    "feedbacks", "form-feedback", "fluxo", "tema", "posts", "mais-projetos", "lista-feedbacks", "form-titulo", "nome",
    "texto", "cargo", "perfil", "aceite", "conta-texto", "erro-nome", "erro-texto", "erro-aceite",
}  # fmt: skip
NOMES_DE_TIPO = {str: "texto", int: "número inteiro", bool: "true ou false", date: "data", list: "lista de textos"}
ANCORA = re.compile(r"\]\(([^)]*)\)")


@dataclass(frozen=True)
class Campo:
    tipo: type = str
    obrigatorio: bool = True
    hosts: frozenset = frozenset()
    email: bool = False
    pasta: str = ""


def link(*hosts: str, **opcoes) -> Campo:
    return Campo(hosts=frozenset(hosts), **opcoes)


OPCIONAL = Campo(obrigatorio=False)
LISTA = Campo(list, obrigatorio=False)
IMAGEM = Campo(obrigatorio=False, pasta="estatico/img")

PAGINA = {
    "nome": Campo(), "cargo": Campo(), "cidade": Campo(), "frase": Campo(), "titulo": Campo(),
    "endereco": Campo(hosts=frozenset({"bellmonte.github.io"})), "iniciais": Campo(), "previa_temas": Campo(),
    "foto": Campo(pasta="estatico/img"), "foto_alt": Campo(), "resumo_trajetoria": Campo(list),
    "envio_de_feedback": link("script.google.com", obrigatorio=False),
}
FERRAMENTA = {"nome": Campo(), "icone": Campo(pasta="estatico/icones")}
LINK = {"nome": Campo(), "url": link("github.com", *LINKEDIN, email=True)}
CODIGO = {"arquivo": Campo(), "entradas": Campo(list), "clientes": Campo(list), "entregas": Campo(list)}
FRENTE = {"nome": Campo(), "itens": LISTA, "comentario": OPCIONAL, "ancora": Campo()}

# arquivo: (chave do bloco, campos)
TIPOS = {
    "projetos": ("projeto", {
        "id": Campo(), "titulo": Campo(), "resumo": Campo(), "url": link("github.com"), "tecnologias": LISTA,
        "imagem": IMAGEM, "figura": Campo(obrigatorio=False, pasta="modelos/figuras"), "imagem_alt": OPCIONAL,
        "ordem": Campo(int), "visivel": Campo(bool),
    }),
    "trajetoria": ("fase", {
        "id": Campo(), "inicio": Campo(int), "fim": Campo(int, obrigatorio=False), "empresa": Campo(),
        "cargos": Campo(), "texto": Campo(), "tecnologias": LISTA,
    }),
    "formacao": ("formacao", {
        "id": Campo(), "curso": Campo(), "instituicao": Campo(), "estado": Campo(),
        "ano": Campo(int, obrigatorio=False), "destaque": Campo(bool, obrigatorio=False),
        "certificado": link("drive.google.com", obrigatorio=False),
    }),
    "publicacoes": ("publicacao", {
        "id": Campo(), "titulo": Campo(), "url": link(*LINKEDIN), "imagem": IMAGEM, "imagem_alt": OPCIONAL,
        "frase": OPCIONAL, "publicado_em": Campo(date), "visivel": Campo(bool),
    }),
}


def erro_de_link(url: str, campo: Campo) -> str:
    if campo.email and re.fullmatch(r"mailto:[^@\s?]+@[^@\s?]+\.[^@\s?]+", url):
        return ""
    try:
        partes = urlsplit(url)
        host, porta = partes.hostname, partes.port
    except ValueError:
        return "link inválido"
    if partes.scheme != "https" or not host or re.search(r"\s", url):
        return "o link precisa começar com https://"
    if host not in campo.hosts or porta or partes.username is not None:
        return f"domínio não permitido, use {' ou '.join(sorted(campo.hosts))}"
    return ""


def erro_de_valor(valor, campo: Campo, raiz: Path) -> str:
    # em Python, bool também é int, e datetime também é date
    if type(valor) is not campo.tipo:
        return f"precisa ser {NOMES_DE_TIPO[campo.tipo]}"
    if campo.tipo is list and not all(isinstance(v, str) and v.strip() for v in valor):
        return "precisa ser uma lista de textos, sem item vazio"
    if campo.obrigatorio and campo.tipo in (str, list) and not (valor.strip() if campo.tipo is str else valor):
        return "está vazio"
    if campo.tipo is str and not valor.strip():
        return "está vazio, preencha ou apague a linha"
    if campo.hosts:
        return erro_de_link(valor, campo)
    if campo.pasta:
        nome = f"{valor}.html.j2" if campo.pasta == "modelos/figuras" else valor
        if Path(nome).name != nome or not (raiz / campo.pasta / nome).is_file():
            return f'arquivo "{nome}" não existe em {campo.pasta}'
        if campo.pasta == "estatico/img" and (raiz / campo.pasta / nome).read_bytes()[:2] != b"\xff\xd8":
            return f'arquivo "{nome}" precisa ser JPEG'
    return ""


class Conferencia:
    def __init__(self, raiz: Path):
        self.raiz = raiz
        self.erros: list[str] = []

    def erro(self, arquivo: str, item: str, campo: str, motivo: str) -> None:
        onde = [f"conteudo/{arquivo}.toml", item and f'item "{item}"', campo and f'campo "{campo}"']
        self.erros.append(", ".join(p for p in onde if p) + f": {motivo}")

    def campos(self, arquivo: str, item: str, dados: dict, esquema: dict) -> None:
        for nome in dados.keys() - esquema.keys():
            self.erro(arquivo, item, nome, "campo desconhecido")
        for nome, campo in esquema.items():
            if nome not in dados:
                if campo.obrigatorio:
                    self.erro(arquivo, item, nome, "falta preencher")
            elif motivo := erro_de_valor(dados[nome], campo, self.raiz):
                self.erro(arquivo, item, nome, motivo)

    def blocos(self, arquivo: str, dados: dict, chave: str, esquema: dict) -> list[dict]:
        itens = dados.get(chave, [])
        if not isinstance(itens, list) or not all(isinstance(i, dict) for i in itens):
            self.erro(arquivo, "", chave, f"cada item precisa começar com [[{chave}]]")
            return []
        for posicao, item in enumerate(itens, 1):
            self.campos(arquivo, str(item.get("id") or item.get("nome") or f"{chave} {posicao}"), item, esquema)
        return itens

    def repetidos(self, arquivo: str, itens: list[dict], campo: str) -> None:
        vistos = set()
        for item in itens:
            valor = item.get(campo)
            if valor is not None and str(valor) in vistos:
                self.erro(arquivo, str(item.get("id", "")), campo, f'"{valor}" está repetido')
            vistos.add(str(valor))


def validar(conteudo: dict, raiz: Path) -> list[str]:
    c = Conferencia(raiz)
    for arquivo in ["pagina", *TIPOS]:
        if arquivo not in conteudo:
            c.erro(arquivo, "", "", "o arquivo não existe")
    for arquivo in conteudo.keys() - {"pagina", *TIPOS}:
        c.erro(arquivo, "", "", "arquivo desconhecido")

    ids: list[tuple[str, str]] = []
    visiveis = set(SECOES)
    for arquivo, (chave, esquema) in TIPOS.items():
        dados = conteudo.get(arquivo, {})
        for sobra in dados.keys() - {chave}:
            c.erro(arquivo, "", sobra, "campo desconhecido")
        itens = c.blocos(arquivo, dados, chave, esquema)
        for campo in {"url", "certificado", "ordem"} & esquema.keys():
            c.repetidos(arquivo, itens, campo)
        for item in itens:
            regras_do_item(c, arquivo, item)
            if isinstance(item.get("id"), str) and item["id"].strip():
                ids.append((arquivo, item["id"]))
                if item.get("visivel", True):
                    visiveis.add(item["id"])

    # o id vira endereço dentro da página, então não pode repetir nem entre arquivos
    vistos = SECOES | RESERVADOS
    for arquivo, id_ in ids:
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", id_):
            c.erro(arquivo, id_, "id", "use só letra minúscula sem acento, número e hífen")
        if id_ in vistos:
            c.erro(arquivo, id_, "id", f'"{id_}" está repetido')
        vistos.add(id_)

    if "pagina" in conteudo:
        regras_da_pagina(c, conteudo["pagina"], visiveis)
    return c.erros


def regras_do_item(c: Conferencia, arquivo: str, item: dict) -> None:
    id_ = str(item.get("id", ""))
    ilustracoes = [k for k in ("imagem", "figura") if k in item]
    if ilustracoes and "imagem_alt" not in item:
        c.erro(arquivo, id_, "imagem_alt", "descreva a imagem para quem usa leitor de tela")
    if len(ilustracoes) > 1:
        c.erro(arquivo, id_, "figura", "use imagem ou figura, não as duas")
    if arquivo == "publicacoes" and ("imagem" in item) == ("frase" in item):
        c.erro(arquivo, id_, "imagem", "preencha imagem ou frase, uma das duas")
    if arquivo == "trajetoria" and isinstance(item.get("fim"), int) and isinstance(item.get("inicio"), int):
        if item["fim"] < item["inicio"]:
            c.erro(arquivo, id_, "fim", "vem antes do início")
    if arquivo == "formacao":
        if item.get("estado") not in ("concluida", "em curso"):
            c.erro(arquivo, id_, "estado", 'use "concluida" ou "em curso"')
        if item.get("estado") == "concluida" and "ano" not in item:
            c.erro(arquivo, id_, "ano", "formação concluída precisa do ano")


def regras_da_pagina(c: Conferencia, pagina: dict, ids: set[str]) -> None:
    c.campos("pagina", "", {k: v for k, v in pagina.items() if k not in ("ferramenta", "link", "codigo")}, PAGINA)
    envio = pagina.get("envio_de_feedback")
    if isinstance(envio, str) and not re.fullmatch(r"https://script\.google\.com/macros/s/[\w-]+/exec", envio):
        c.erro("pagina", "", "envio_de_feedback", "use o endereço do app da Web, que termina em /exec")
    c.blocos("pagina", pagina, "ferramenta", FERRAMENTA)
    c.blocos("pagina", pagina, "link", LINK)
    codigo = pagina.get("codigo", {})
    if not isinstance(codigo, dict):
        c.erro("pagina", "", "codigo", "precisa começar com [codigo]")
        codigo = {}
    c.campos("pagina", "codigo", {k: v for k, v in codigo.items() if k != "frente"}, CODIGO)
    for frente in c.blocos("pagina", codigo, "frente", FRENTE):
        if "ancora" in frente and frente["ancora"] not in ids:
            c.erro("pagina", str(frente.get("nome", "")), "ancora", f'"{frente["ancora"]}" não existe na página')
    resumo = pagina.get("resumo_trajetoria")
    for paragrafo in resumo if isinstance(resumo, list) else []:
        for alvo in ANCORA.findall(str(paragrafo)):
            if alvo.removeprefix("#") not in ids or not alvo.startswith("#"):
                c.erro("pagina", "", "resumo_trajetoria", f'link "{alvo}" não existe na página')
