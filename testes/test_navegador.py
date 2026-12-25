"""Comportamento da página num navegador de verdade."""

import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

import pytest
from playwright.sync_api import sync_playwright

from gerar import gerar

COMPUTADOR = {"width": 1366, "height": 768}
CELULAR = {"width": 390, "height": 844}


class Silencioso(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


@pytest.fixture(scope="module")
def endereco(tmp_path_factory):
    site = gerar(tmp_path_factory.mktemp("saida") / "site").parent
    servidor = ThreadingHTTPServer(("127.0.0.1", 0), partial(Silencioso, directory=site))
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{servidor.server_port}/"
    servidor.shutdown()


@pytest.fixture(scope="module")
def navegador():
    with sync_playwright() as p:
        aberto = p.chromium.launch()
        yield aberto
        aberto.close()


@pytest.fixture
def abrir(navegador, endereco):
    """Abre a página e, no fim do teste, confere que nada deu erro nem saiu do site."""
    contextos, erros, pedidos = [], [], []

    def _abrir(tela=COMPUTADOR, inicio="", destino="", **opcoes):
        contexto = navegador.new_context(viewport=tela, **({"reduced_motion": "reduce"} | opcoes))
        contextos.append(contexto)
        if inicio:
            contexto.add_init_script(inicio)
        pagina = contexto.new_page()
        pagina.on("pageerror", lambda e: erros.append(str(e)))
        pagina.on("console", lambda m: erros.append(m.text) if m.type == "error" else None)
        pagina.on("request", lambda r: pedidos.append(r.url))
        pagina.goto(endereco + destino)
        return pagina

    yield _abrir
    cookies = [c for contexto in contextos for c in contexto.cookies()]
    for contexto in contextos:
        contexto.close()
    assert erros == []
    assert cookies == []
    assert [p for p in pedidos if not p.startswith(endereco)] == []


def tema(pagina):
    return pagina.evaluate("document.documentElement.dataset.tema")


def atual(pagina):
    return pagina.evaluate("document.querySelector('.menu [aria-current]')?.textContent")


# Tema


@pytest.mark.parametrize(("sistema", "esperado"), [("dark", "escuro"), ("light", "claro")])
def test_tema_comeca_pelo_sistema_e_a_escolha_fica(abrir, sistema, esperado):
    pagina = abrir(color_scheme=sistema)
    assert tema(pagina) == esperado
    pagina.click("#tema")
    outro = tema(pagina)
    assert outro != esperado
    pagina.reload()
    assert tema(pagina) == outro
    assert pagina.get_attribute("#tema", "aria-label") == f"Usar tema {esperado}"


def test_sem_escolha_o_tema_acompanha_o_sistema(abrir):
    pagina = abrir(color_scheme="light")
    pagina.emulate_media(color_scheme="dark")
    pagina.wait_for_function("document.documentElement.dataset.tema === 'escuro'")


def test_navegador_sem_armazenamento_continua_funcionando(abrir):
    bloqueio = "Object.defineProperty(window, 'localStorage', { get() { throw new DOMException('bloqueado') } })"
    pagina = abrir(inicio=bloqueio)
    antes = tema(pagina)
    pagina.click("#tema")
    assert tema(pagina) != antes


# Menu


def test_menu_marca_cada_secao_ate_a_ultima(abrir):
    pagina = abrir()
    nomes = pagina.locator(".menu a").all_text_contents()
    assert nomes == ["Projetos", "Trajetória", "Formação", "Publicações"]
    for nome in nomes:
        pagina.click(f".menu a:text-is('{nome}')")
        pagina.wait_for_timeout(100)
        assert atual(pagina) == nome
    pagina.evaluate("scrollTo(0, 0)")
    pagina.wait_for_timeout(300)
    pagina.mouse.move(900, 400)
    for _ in range(12):
        pagina.mouse.wheel(0, 900)
        pagina.wait_for_timeout(30)
    pagina.wait_for_function("document.querySelector('.menu [aria-current]')?.textContent === 'Publicações'")


def test_link_direto_abre_na_secao(abrir):
    pagina = abrir(destino="#formacao")
    pagina.wait_for_function("document.querySelector('.menu [aria-current]')?.textContent === 'Formação'")
    assert pagina.locator("#formacao h2").bounding_box()["y"] < 300


def test_frente_do_bloco_de_codigo_leva_a_prova(abrir):
    pagina = abrir()
    pagina.click(".codigo a:text-is('bi_e_analise')")
    pagina.wait_for_timeout(200)
    caixa = pagina.locator("#power-bi").bounding_box()
    assert 0 <= caixa["y"] < COMPUTADOR["height"]


# Carrosséis


@pytest.mark.parametrize("movimento", ["reduce", "no-preference"])
@pytest.mark.parametrize("tela", [COMPUTADOR, CELULAR], ids=["computador", "celular"])
def test_setas_vao_ate_o_fim_e_voltam(abrir, tela, movimento):
    pagina = abrir(tela=tela, reduced_motion=movimento)
    for id_ in ("projetos", "publicacoes"):
        voltar, avancar = pagina.locator(f"#{id_} .setas button").all()
        assert voltar.is_disabled() and avancar.is_enabled()
        for botao, contrario in ((avancar, voltar), (voltar, avancar)):
            for _ in range(8):
                botao.evaluate("b => b.click()")
                pagina.wait_for_timeout(450 if movimento == "no-preference" else 60)
            assert botao.is_disabled() and contrario.is_enabled()


def test_setas_somem_quando_tudo_cabe(abrir):
    pagina = abrir()
    pagina.evaluate("document.querySelectorAll('#posts li:nth-child(n+3)').forEach(e => e.remove()); dispatchEvent(new Event('resize'))")
    assert not pagina.locator("#publicacoes .setas").is_visible()


# Fluxo do sistema assistido

CAMINHOS = {"completo": 11, "volta": 15, "direto": 3}
ACELERAR = """
    // cada quadro da página vale 60 ms, para o caminho inteiro caber em poucos segundos
    const real = requestAnimationFrame.bind(window);
    let relogio = 0;
    window.requestAnimationFrame = (f) => real(() => { relogio += 60; f(relogio); });
"""


@pytest.mark.parametrize("tela", [COMPUTADOR, CELULAR], ids=["computador", "celular"])
@pytest.mark.parametrize("caminho", CAMINHOS)
def test_caminho_do_fluxo_chega_ao_fim(abrir, tela, caminho):
    pagina = abrir(tela=tela, inicio=ACELERAR, reduced_motion="no-preference")
    pagina.locator("#fluxo").scroll_into_view_if_needed()
    pagina.click(f"[data-m={caminho}]")
    assert pagina.get_attribute(f"[data-m={caminho}]", "aria-pressed") == "true"
    pagina.wait_for_function(
        """() => {
            const desenho = [...document.querySelectorAll('.fluxo')].find((s) => s.clientWidth);
            return desenho.querySelector('[data-n=pub].on') && desenho.querySelectorAll('.tq.on').length === 16;
        }""",
        timeout=20_000,
    )
    fora = pagina.locator("#fluxo .fora").count()
    assert (fora == 0) == (caminho == "completo")


def test_pausar_para_o_fluxo_e_animar_retoma(abrir):
    pagina = abrir(reduced_motion="no-preference")
    pagina.locator("#fluxo").scroll_into_view_if_needed()
    foto = "document.querySelector('.f-larga').innerHTML"
    pagina.click(".f-pausa")
    assert pagina.text_content(".f-pausa") == "Animar"
    pagina.wait_for_timeout(400)
    antes = pagina.evaluate(foto)
    pagina.wait_for_timeout(1500)
    assert pagina.evaluate(foto) == antes
    pagina.click(".f-pausa")
    pagina.wait_for_function(f"antes => {foto} !== antes", arg=antes)


def test_movimento_reduzido_comeca_parado_e_aceso(abrir):
    pagina = abrir()
    pagina.locator("#fluxo").scroll_into_view_if_needed()
    assert pagina.text_content(".f-pausa") == "Animar"
    assert pagina.evaluate("document.getAnimations().length") == 0
    pagina.click("[data-m=direto]")
    assert pagina.locator(".f-larga .l.on").count() == 2


# Teclado e página sem script


def test_tudo_se_alcanca_e_se_aciona_pelo_teclado(abrir):
    pagina = abrir()
    esperados = pagina.evaluate(
        """[...document.querySelectorAll('a, button')].flatMap((e, i) => e.checkVisibility() && !e.disabled ? [i] : [])"""
    )
    alcancados = set()
    for _ in range(90):
        pagina.keyboard.press("Tab")
        alcancados.add(
            pagina.evaluate(
                """() => {
                    const e = document.activeElement;
                    if (e === document.body) return -1;
                    const s = getComputedStyle(e);
                    if (s.outlineStyle === 'none' || parseFloat(s.outlineWidth) < 3) return 'sem foco visível';
                    return [...document.querySelectorAll('a, button')].indexOf(e);
                }"""
            )
        )
    assert "sem foco visível" not in alcancados
    assert set(esperados) <= alcancados

    antes = tema(pagina)
    pagina.focus("#tema")
    pagina.keyboard.press("Enter")
    assert tema(pagina) != antes
    pagina.focus("#posts")
    pagina.keyboard.press("ArrowRight")
    pagina.wait_for_function("document.getElementById('posts').scrollLeft > 0")


def test_sem_javascript_o_conteudo_aparece_e_os_controles_somem(abrir):
    pagina = abrir(java_script_enabled=False)
    for id_ in ("projetos", "trajetoria", "formacao", "publicacoes", "fluxo"):
        assert pagina.locator(f"#{id_}").is_visible()
    for controle in ("#tema", ".f-barra", ".setas"):
        assert not pagina.locator(controle).first.is_visible()


# Primeira tela


@pytest.mark.parametrize(("largura", "altura"), [(360, 640), (1366, 768)])
def test_apresentacao_cabe_na_primeira_tela(abrir, largura, altura):
    pagina = abrir(tela={"width": largura, "height": altura})
    for parte in (".foto", "h1", ".papel", ".lugar", ".frase"):
        caixa = pagina.locator(parte).bounding_box()
        assert caixa["y"] >= 0 and caixa["y"] + caixa["height"] <= altura, parte
