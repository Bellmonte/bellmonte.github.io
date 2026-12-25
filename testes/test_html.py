import re
from html.parser import HTMLParser

import pytest

from conftest import EXEMPLO

from gerar import RAIZ, gerar, ler_conteudo, montar_html, organizar, tamanho_da_imagem, texto_rico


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
        self.marcas, self.classes, self.textos = [], set(), []
        self.feed(html)
        self.texto = " ".join(" ".join(self.textos).split())

    def handle_starttag(self, marca, atributos):
        atributos = dict(atributos)
        self.marcas.append((marca, atributos))
        self.classes |= set((atributos.get("class") or "").split())

    def handle_data(self, texto):
        self.textos.append(texto)


@pytest.fixture(scope="module")
def dados():
    """O que a página precisa mostrar, já ordenado e sem o que está escondido."""
    return organizar(ler_conteudo())


def test_conteudo_aparece_inteiro_e_na_ordem(html, dados):
    pagina, codigo = dados["pagina"], dados["pagina"]["codigo"]
    esperados = [pagina[k] for k in ("nome", "cargo", "cidade", "frase")]
    esperados += [nome for _, nome in dados["menu"]] + [i["nome"] for i in pagina["link"]]
    esperados += [codigo["arquivo"], *codigo["entradas"]]
    for f in codigo["frente"]:
        esperados += [f["nome"], *(f["itens"] or ["None"])] + ([f["comentario"]] if f["comentario"] else [])
    esperados += [*codigo["clientes"], *codigo["entregas"], "Projetos"]
    for p in dados["projetos"]:
        esperados += [p["titulo"], p["resumo"], *(p["tecnologias"] or []), "Ver no GitHub"]
    esperados += ["Trajetória", *(re.split(r"\*\*|\[|\]\(.*?\)", " ".join(pagina["resumo_trajetoria"])))]
    for f in dados["fases"]:
        periodo = f"{f['inicio']} a {f['fim']}" if f["fim"] else f"Desde {f['inicio']}"
        esperados += [periodo, f"{f['cargos']}, {f['empresa']}", f["texto"], *(f["tecnologias"] or [])]
    esperados += ["Formação"]
    for f in dados["destaques"] + dados["cursos"]:
        esperados += [str(f["ano"] or "Em curso"), f["curso"], f["instituicao"]]
        esperados += ["Ver certificado"] if f["certificado"] else []
    esperados += ["Publicações"]
    for p in dados["publicacoes"]:
        esperados += ([p["frase"]] if p["frase"] else []) + [p["titulo"]]

    texto, posicao = Leitor(html).texto, 0
    for esperado in filter(None, (" ".join(e.split()) for e in esperados)):
        achado = texto.find(esperado, posicao)
        assert achado >= 0, f'"{esperado}" falta ou está fora de ordem'
        posicao = achado + len(esperado)


def test_cada_link_leva_ao_endereco_do_conteudo(html, dados):
    pagina = dados["pagina"]
    esperados = [f"#{id_}" for id_, _ in dados["menu"]] + [i["url"] for i in pagina["link"]]
    esperados += [f"#{f['ancora']}" for f in pagina["codigo"]["frente"]]
    esperados += [p["url"] for p in dados["projetos"]]
    esperados += re.findall(r"\]\((.*?)\)", " ".join(pagina["resumo_trajetoria"]))
    esperados += [f["certificado"] for f in dados["destaques"] + dados["cursos"] if f["certificado"]]
    esperados += [p["url"] for p in dados["publicacoes"]]
    assert [a["href"] for m, a in Leitor(html).marcas if m == "a"] == esperados


def test_ferramentas_tem_nome_e_desenho(html, dados):
    lista = re.search(r'<ul class="stack".*?</ul>', html, re.S).group()
    nomes = [a["aria-label"] for m, a in Leitor(lista).marcas if m == "svg"]
    assert nomes == [f["nome"] for f in dados["pagina"]["ferramenta"]]
    assert all(len(a["d"]) > 20 for m, a in Leitor(lista).marcas if m == "path")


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


def test_imagens_tem_descricao_e_tamanho(html, dados):
    imagens = [a for m, a in Leitor(html).marcas if m == "img"]
    itens = dados["projetos"] + dados["publicacoes"]
    esperadas = [dados["pagina"]["foto"]] + [i["imagem"] for i in itens if i["imagem"]]
    assert [a["src"] for a in imagens] == [f"img/{nome}" for nome in esperadas]
    assert all(a["alt"].strip() and int(a["width"]) and int(a["height"]) for a in imagens)


def test_nao_mostra_data_de_publicacao_nem_telefone(html):
    assert not re.search(r"20\d\d-\d\d-\d\d", html)
    sem_links = re.sub(r'(href|d)="[^"]*"', "", html)
    assert not re.search(r"\(?\b[1-9]\d\)?[ .-]?9?\d{4}[ .-]?\d{4}\b", sem_links)
    assert "tel:" not in html and "wa.me" not in html


def test_primeira_carga_cabe_em_1_mb(site, html):
    # imagem de post antigo continua na pasta, mas ninguém baixa
    usados = {a["src"] for _, a in Leitor(html).marcas if "src" in a}
    usados |= {"index.html", "css/pagina.css", "img/icone-48.png"}
    usados |= {f"fontes/{a.name}" for a in (site / "fontes").glob("*.woff2")}
    assert sum((site / u).stat().st_size for u in usados) <= 1_000_000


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


def test_css_nao_tem_classe_sem_uso(site, html_404):
    # o exemplo e um feedback completo usam todas as opções
    feedback = {"nome": "Ana", "texto": "Texto", "cargo": "Cargo", "lugar": "Trabalho", "perfil": "https://www.linkedin.com/in/ana"}
    usadas = Leitor(montar_html(ler_conteudo(EXEMPLO), feedbacks=[feedback]) + html_404).classes
    css = re.sub(r"/\*.*?\*/|url\([^)]*\)", "", (site / "css" / "pagina.css").read_text(encoding="utf-8"), flags=re.S)
    scripts = "".join(a.read_text(encoding="utf-8") for a in (site / "js").glob("*.js"))
    sobra = {c for c in re.findall(r"\.([a-z][\w-]*)", css) if c not in usadas and f"'{c}'" not in scripts}
    assert sobra == set()


def test_tema_escuro_e_igual_pela_escolha_e_pelo_sistema(site):
    css = (site / "css" / "pagina.css").read_text(encoding="utf-8")
    blocos = re.findall(r':root(?:\[data-tema="escuro"\]|:not\(\[data-tema\]\)) \{(.*?)\}', css, re.S)
    assert len(blocos) == 2 and blocos[0].split() == blocos[1].split()


def test_secao_vazia_some_da_pagina_e_do_menu():
    conteudo = ler_conteudo(EXEMPLO)
    conteudo["publicacoes"] = {}
    html = montar_html(conteudo)
    assert "publicacoes" not in html and "Publicações" not in html


def test_texto_com_html_sai_escapado():
    conteudo = ler_conteudo(EXEMPLO)
    conteudo["projetos"]["projeto"][1]["titulo"] = '<script>alert("x")</script>'
    assert "<script>alert" not in montar_html(conteudo)
    assert texto_rico("**a** <b> [c](#d)") == '<strong>a</strong> &lt;b&gt; <a href="#d">c</a>'


def test_nao_sobra_figura_sem_uso():
    usadas = {p.get("figura") for p in ler_conteudo()["projetos"]["projeto"]}
    assert {a.name.removesuffix(".html.j2") for a in (RAIZ / "modelos" / "figuras").iterdir()} <= usadas
