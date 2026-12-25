import re
from html import unescape
from html.parser import HTMLParser

import pytest

from gerar import RAIZ, gerar, ler_conteudo, montar_html, tamanho_da_imagem, texto_rico


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    return gerar(tmp_path_factory.mktemp("saida") / "site").parent


@pytest.fixture(scope="module")
def html(site):
    return (site / "index.html").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def html_404(site):
    return (site / "404.html").read_text(encoding="utf-8")


class Leitor(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.marcas, self.classes = [], set()
        self.feed(html)

    def handle_starttag(self, marca, atributos):
        atributos = dict(atributos)
        self.marcas.append((marca, atributos))
        self.classes |= set((atributos.get("class") or "").split())


def test_todo_o_conteudo_visivel_esta_no_html(html):
    texto = unescape(html)
    c = ler_conteudo()
    esperados = [c["pagina"][k] for k in ("nome", "cargo", "cidade", "frase")]
    esperados += [t for p in c["projetos"]["projeto"] for t in (p["titulo"], p["resumo"], p["url"])]
    esperados += [t for f in c["trajetoria"]["fase"] for t in (f["cargos"], f["empresa"], f["texto"])]
    esperados += [t for f in c["formacao"]["formacao"] for t in (f["curso"], f["instituicao"])]
    esperados += [t for p in c["publicacoes"]["publicacao"] for t in (p["titulo"], p["url"])]
    assert [e for e in esperados if e not in texto] == []


def test_links_internos_existem_e_ids_nao_repetem(html):
    marcas = Leitor(html).marcas
    ids = [a["id"] for _, a in marcas if "id" in a]
    assert len(ids) == len(set(ids))
    assert {a["href"][1:] for _, a in marcas if a.get("href", "").startswith("#")} <= set(ids)


def test_arquivos_usados_existem_e_sao_do_proprio_site(site, html):
    marcas = Leitor(html).marcas
    usados = [a["src"] for _, a in marcas if "src" in a] + [a["href"] for m, a in marcas if m == "link"]
    usados.remove(ler_conteudo()["pagina"]["endereco"])  # o endereço canônico é a própria página
    css = (site / "css" / "pagina.css").read_text(encoding="utf-8")
    usados += ["css/" + u for u in re.findall(r'url\("([^"]+)"\)', css)]
    assert usados and all((site / u).is_file() for u in usados), usados


def test_imagens_tem_descricao_e_tamanho(html):
    imagens = [a for m, a in Leitor(html).marcas if m == "img"]
    assert len(imagens) == 8
    assert all(a["alt"].strip() and int(a["width"]) and int(a["height"]) for a in imagens)


def test_nao_mostra_data_de_publicacao_nem_telefone(html):
    assert not re.search(r"20\d\d-\d\d-\d\d", html)
    sem_links = re.sub(r'(href|d)="[^"]*"', "", html)
    assert not re.search(r"\(?\b[1-9]\d\)?[ .-]?9?\d{4}[ .-]?\d{4}\b", sem_links)
    assert "tel:" not in html and "wa.me" not in html


def test_primeira_carga_cabe_em_1_mb(site):
    # a prévia e o ícone grande só são baixados por outros sites e aparelhos
    fora = {"previa.jpg", "icone-180.png", "404.html", "OFL.txt"}
    arquivos = [a for a in site.rglob("*") if a.is_file() and a.name not in fora and a.parent.name != "icones"]
    assert sum(a.stat().st_size for a in arquivos) <= 1_000_000


def test_previa_do_link(site, html):
    metas = {a.get("property"): a.get("content") for m, a in Leitor(html).marcas if m == "meta"}
    endereco = ler_conteudo()["pagina"]["endereco"]
    assert metas["og:title"] and metas["og:description"] and metas["og:url"] == endereco
    assert (site / metas["og:image"].removeprefix(endereco)).is_file()
    assert tamanho_da_imagem("previa.jpg") == (1200, 630)


def test_pagina_de_erro_funciona_em_qualquer_endereco(site, html_404):
    marcas = Leitor(html_404).marcas
    caminhos = [a.get("src") or a.get("href") for _, a in marcas if a.get("src") or a.get("href")]
    assert "/" in caminhos and all(c.startswith("/") for c in caminhos)
    assert all((site / c[1:]).exists() for c in caminhos)


def test_css_nao_tem_classe_sem_uso(site, html, html_404):
    css = re.sub(r"/\*.*?\*/|url\([^)]*\)", "", (site / "css" / "pagina.css").read_text(encoding="utf-8"), flags=re.S)
    scripts = "".join(a.read_text(encoding="utf-8") for a in (site / "js").glob("*.js"))
    sobra = {c for c in re.findall(r"\.([a-z][\w-]*)", css) if c not in Leitor(html + html_404).classes and f"'{c}'" not in scripts}
    assert sobra == set()


def test_tema_escuro_e_igual_pela_escolha_e_pelo_sistema(site):
    css = (site / "css" / "pagina.css").read_text(encoding="utf-8")
    blocos = re.findall(r':root(?:\[data-tema="escuro"\]|:not\(\[data-tema\]\)) \{(.*?)\}', css, re.S)
    assert len(blocos) == 2 and blocos[0].split() == blocos[1].split()


def test_secao_vazia_some_da_pagina_e_do_menu():
    conteudo = ler_conteudo()
    conteudo["publicacoes"] = {}
    html = montar_html(conteudo)
    assert "publicacoes" not in html and "Publicações" not in html


def test_texto_com_html_sai_escapado():
    conteudo = ler_conteudo()
    conteudo["projetos"]["projeto"][1]["titulo"] = '<script>alert("x")</script>'
    assert "<script>alert" not in montar_html(conteudo)
    assert texto_rico("**a** <b> [c](#d)") == '<strong>a</strong> &lt;b&gt; <a href="#d">c</a>'


def test_nao_sobra_figura_sem_uso():
    usadas = {p.get("figura") for p in ler_conteudo()["projetos"]["projeto"]}
    assert {a.name.removesuffix(".html.j2") for a in (RAIZ / "modelos" / "figuras").iterdir()} <= usadas
