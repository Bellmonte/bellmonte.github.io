"""A página em telas, letras e condições fora do comum."""

import random
import re
from pathlib import Path

import axe_playwright_python
import pytest
from conftest import CELULAR, COMPUTADOR

AXE = Path(axe_playwright_python.__file__).with_name("axe.min.js")
so_chromium = pytest.mark.parametrize("motor", ["chromium"], indirect=True)

# Devolve o que passa da largura da tela e o texto que vaza da caixa.
MEDIR = """() => {
    const largura = document.documentElement.clientWidth;
    const nome = (e) => `${e.tagName}.${e.getAttribute('class')} "${e.textContent.trim().slice(0, 25)}"`;
    const achados = [];
    if (document.documentElement.scrollWidth > largura) achados.push('rolagem horizontal');
    for (const e of document.querySelectorAll('body *:not(svg *, script)')) {
        const r = e.getBoundingClientRect();
        if (!r.width || e.closest('.trilho, .so-leitor')) continue;
        if (r.right > largura + 1 || r.left < -1) achados.push('fora da tela: ' + nome(e));
    }
    for (const e of document.querySelectorAll('h1, h2, h3, p, a, button, span')) {
        const caixa = e.closest('.quem, .post, .projeto, .destaques li, .fase, .curso, button');
        if (!caixa || !e.offsetParent || e.closest('svg')) continue;
        const texto = document.createRange();
        texto.selectNodeContents(e);
        const r = texto.getBoundingClientRect();
        if (r.width && r.right > caixa.getBoundingClientRect().right + 1) achados.push('texto cortado: ' + nome(e));
    }
    return [...new Set(achados)].slice(0, 5);
}"""

TELAS = [
    (320, 568), (344, 882), (360, 640), (412, 915), (600, 960), (639, 800), (640, 800), (667, 375), (699, 900),
    (700, 900), (820, 1180), (844, 390), (1024, 768), (1079, 800), (1080, 800), (1280, 600), (1366, 500),
    (1440, 420), (1920, 1080), (2199, 1200), (2200, 1200), (3440, 1440), (3840, 2160),
]  # fmt: skip


def test_todo_texto_fica_visivel(abrir):
    pagina = abrir()
    for tela in (COMPUTADOR, CELULAR):
        pagina.set_viewport_size(tela)
        pagina.wait_for_timeout(60)
        # fora da conta: o menu, que some no celular, o fluxo, que tem dois desenhos, e a janela fechada
        apagados = pagina.evaluate(
            """[...document.querySelectorAll('h1, h2, h3, p, li, a, .ano, .fala')]
                .filter((e) => !e.closest('.menu, .so-leitor, .fluxo, dialog'))
                .filter((e) => {
                    const r = e.getBoundingClientRect();
                    const cor = getComputedStyle(e).color;
                    const visto = e.checkVisibility({ opacityProperty: true, visibilityProperty: true });
                    return !visto || r.width < 2 || r.height < 2 || /, 0\\)|\\/ 0\\)/.test(cor);
                })
                .map((e) => e.className + ' ' + e.textContent.trim().slice(0, 30))"""
        )
        assert apagados == []


def test_coluna_cabe_sem_rolar_nas_janelas_comuns(abrir):
    pagina = abrir()
    for largura, altura in ((1280, 720), (1366, 640), (1440, 900), (1920, 1080), (2560, 1440)):
        pagina.set_viewport_size({"width": largura, "height": altura})
        pagina.wait_for_timeout(60)
        assert pagina.evaluate("(e => e.scrollHeight - e.clientHeight)(document.querySelector('.quem'))") <= 1


def test_nada_vaza_em_nenhuma_tela(abrir):
    pagina = abrir()
    problemas = {}
    for largura, altura in TELAS:
        pagina.set_viewport_size({"width": largura, "height": altura})
        pagina.wait_for_timeout(60)
        if achados := pagina.evaluate(MEDIR):
            problemas[f"{largura}x{altura}"] = achados
    assert problemas == {}


@pytest.mark.parametrize(("largura", "altura"), [(683, 384), (320, 256)], ids=["200%", "400%"])
def test_zoom(abrir, largura, altura):
    assert abrir(tela={"width": largura, "height": altura}, device_scale_factor=2).evaluate(MEDIR) == []


@pytest.mark.parametrize(
    "estilo",
    [
        "html { font-size: 200% !important }",
        "* { line-height: 1.5 !important; letter-spacing: .12em !important; word-spacing: .16em !important }"
        "p { margin-bottom: 2em !important }",
    ],
    ids=["letra de 200%", "espaçamento de leitura"],
)
@pytest.mark.parametrize("largura", [390, 1366, 1920])
def test_texto_ajustado_pela_pessoa(abrir, estilo, largura):
    pagina = abrir(tela={"width": largura, "height": 844})
    pagina.add_style_tag(content=estilo)
    pagina.wait_for_timeout(100)
    assert pagina.evaluate(MEDIR) == []


@pytest.mark.parametrize("largura", [390, 1366])
def test_sem_imagem_e_sem_fonte(abrir, largura):
    pagina = abrir(tela={"width": largura, "height": 844}, bloquear=re.compile(r"\.(jpg|woff2)$"))
    assert pagina.evaluate(MEDIR) == []


def test_alvo_de_toque_tem_44_px_no_celular(abrir):
    pagina = abrir(tela=CELULAR)
    # link no meio do texto e do bloco de código fica fora da regra
    pequenos = pagina.evaluate(
        """[...document.querySelectorAll('a, button')]
            .filter((e) => e.checkVisibility() && !e.closest('.codigo, .sobre'))
            .filter((e) => { const r = e.getBoundingClientRect(); return r.height < 44 || r.width < 44; })
            .map((e) => e.textContent.trim())"""
    )
    assert pequenos == []


def test_girar_o_aparelho_e_voltar(abrir):
    pagina = abrir()
    for tela in (CELULAR, {"width": 844, "height": 390}, {"width": 1366, "height": 700}):
        pagina.set_viewport_size(tela)
        pagina.wait_for_timeout(80)
        assert pagina.evaluate(MEDIR) == []


@pytest.mark.parametrize("largura", [390, 1366])
def test_conteudo_que_cresce_nao_vaza(abrir, largura):
    pagina = abrir(tela={"width": largura, "height": 844})
    pagina.evaluate(
        """() => {
            const longa = 'Pneumoultramicroscopicossilicovulcanoconiotico'.repeat(3);
            for (const s of ['h1', '.papel', '.frase', '.fase h3', '.projeto h3', '.projeto p', '.post h3', '.curso h3',
                             '.destaques h3', '.tags li']) document.querySelector(s).textContent = longa;
            const fase = document.querySelector('.fase');
            const post = document.querySelector('.post');
            for (let i = 0; i < 30; i++) { fase.after(fase.cloneNode(true)); post.after(post.cloneNode(true)); }
            dispatchEvent(new Event('resize'));
        }"""
    )
    vazando = """[...document.querySelectorAll('.post, .trilho .projeto')]
        .filter((e) => e.scrollWidth > e.clientWidth + 1).length"""
    assert pagina.evaluate(MEDIR) == [] and pagina.evaluate(vazando) == 0


# Daqui para baixo, só no Chromium: ou o recurso só existe nele, ou o motor não muda a resposta


@so_chromium
@pytest.mark.parametrize("sistema", ["light", "dark"])
@pytest.mark.parametrize("tela", [COMPUTADOR, CELULAR], ids=["computador", "celular"])
def test_acessibilidade(abrir, tela, sistema):
    pagina = abrir(tela=tela, color_scheme=sistema)
    pagina.add_script_tag(path=AXE)
    regras = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"]
    resposta = pagina.evaluate("regras => axe.run(document, { runOnly: regras })", regras)
    assert [(v["id"], v["nodes"][0]["target"]) for v in resposta["violations"]] == []


@so_chromium
@pytest.mark.parametrize("sistema", ["light", "dark"])
def test_pagina_de_erro(abrir, sistema):
    pagina = abrir(tela={"width": 320, "height": 568}, destino="404.html", color_scheme=sistema)
    assert pagina.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
    pagina.add_script_tag(path=AXE)
    assert pagina.evaluate("axe.run().then(r => r.violations.map(v => v.id))") == []
    pagina.click("a")
    assert pagina.locator("h1").text_content() == "Matheus Belmonte"


@so_chromium
def test_alto_contraste(abrir):
    assert abrir(forced_colors="active").evaluate(MEDIR) == []


@so_chromium
def test_no_papel_tudo_aparece_e_sai_claro(abrir):
    pagina = abrir(tela={"width": 794, "height": 1123}, color_scheme="dark")
    pagina.emulate_media(media="print")
    fora = """[...document.querySelectorAll('.trilho > li')]
        .filter((e) => { const r = e.getBoundingClientRect(); return r.left < 0 || r.right > innerWidth; }).length"""
    assert pagina.evaluate(fora) == 0
    assert pagina.evaluate(MEDIR) == []
    assert pagina.evaluate("getComputedStyle(document.querySelector('h1')).color") == "rgb(16, 28, 47)"


@so_chromium
@pytest.mark.parametrize("semente", [1, 2, 3])
def test_uso_aleatorio(abrir, semente):
    sorteio = random.Random(semente)
    pagina = abrir(tela=CELULAR if semente == 2 else COMPUTADOR, reduced_motion="no-preference")
    pagina.evaluate(
        """addEventListener('click', (e) => {
            const link = e.target.closest?.('a');
            if (link && !link.hash) e.preventDefault();
        }, true)"""
    )
    inicio = pagina.url.split("#")[0]
    for _ in range(300):
        acao = sorteio.random()
        tela = pagina.viewport_size
        if acao < 0.5:
            pagina.mouse.click(sorteio.randrange(tela["width"]), sorteio.randrange(tela["height"]))
        elif acao < 0.7:
            pagina.mouse.wheel(0, sorteio.randrange(-1200, 1200))
        elif acao < 0.95:
            pagina.keyboard.press(sorteio.choice(["Tab", "Enter", "Escape", "Space", "ArrowRight", "End", "Home"]))
        else:
            pagina.set_viewport_size({"width": sorteio.randrange(320, 1900), "height": sorteio.randrange(400, 1100)})
    assert pagina.url.split("#")[0] == inicio
    assert pagina.evaluate(MEDIR) == []
