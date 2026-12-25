"""Comportamento da página num navegador de verdade."""

import pytest
from conftest import CELULAR, COMPUTADOR


def tema(pagina):
    return pagina.evaluate("document.documentElement.dataset.tema")


def esperar_no_menu(pagina, nome):
    pagina.wait_for_function("nome => document.querySelector('.menu [aria-current]')?.textContent === nome", arg=nome)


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
        esperar_no_menu(pagina, nome)
    pagina.evaluate("scrollTo(0, 0)")
    pagina.wait_for_timeout(300)
    pagina.mouse.move(900, 400)
    for _ in range(12):
        pagina.mouse.wheel(0, 900)
        pagina.wait_for_timeout(30)
    esperar_no_menu(pagina, "Publicações")


def test_link_direto_abre_na_secao(abrir):
    pagina = abrir(destino="#formacao")
    esperar_no_menu(pagina, "Formação")
    assert pagina.locator("#formacao h2").bounding_box()["y"] < 300


@pytest.mark.parametrize("movimento", ["reduce", "no-preference"])
@pytest.mark.parametrize("tela", [COMPUTADOR, CELULAR], ids=["computador", "celular"])
def test_cada_frente_do_codigo_leva_ao_destino_inteiro(abrir, tela, movimento):
    pagina = abrir(tela=tela, reduced_motion=movimento)
    for link in pagina.locator(".codigo a").all():
        destino = link.get_attribute("href")
        link.click()
        # o começo do destino fica na tela, sem cortar nos lados
        pagina.wait_for_function(
            """id => {
                const r = document.querySelector(id).getBoundingClientRect();
                const trilho = document.querySelector(id).closest('.trilho')?.getBoundingClientRect();
                const cabe = !trilho || (r.left >= trilho.left - 1 && r.right <= trilho.right + 1);
                return r.top >= -40 && r.top < innerHeight / 2 && cabe;
            }""",
            arg=destino,
        )
        pagina.evaluate("scrollTo({ top: 0, behavior: 'instant' })")


def test_endereco_de_um_projeto_abre_nele_inteiro(abrir):
    pagina = abrir(destino="#power-bi")
    pagina.wait_for_function(
        """() => {
            const trilho = document.querySelector('#mais-projetos').getBoundingClientRect();
            const r = document.querySelector('#power-bi').getBoundingClientRect();
            return scrollY > 0 && r.left >= trilho.left - 1 && r.right <= trilho.right + 1;
        }"""
    )


# Carrosséis


@pytest.mark.parametrize("movimento", ["reduce", "no-preference"])
@pytest.mark.parametrize("tela", [COMPUTADOR, CELULAR], ids=["computador", "celular"])
def test_setas_vao_ate_o_fim_e_voltam(abrir, tela, movimento):
    pagina = abrir(tela=tela, reduced_motion=movimento)
    for id_ in ("projetos", "publicacoes"):
        voltar, avancar = pagina.locator(f"#{id_} .setas button").all()
        avancar.scroll_into_view_if_needed()  # o Firefox não anima o que está fora da tela
        assert voltar.is_disabled() and avancar.is_enabled()
        for botao, contrario in ((avancar, voltar), (voltar, avancar)):
            for _ in range(30):
                if botao.is_disabled():
                    break
                botao.evaluate("b => b.click()")
                pagina.wait_for_timeout(450 if movimento == "no-preference" else 60)
            assert botao.is_disabled() and contrario.is_enabled()


def test_dois_cliques_rapidos_andam_dois_itens(abrir):
    pagina = abrir(reduced_motion="no-preference")
    avancar = pagina.locator("#publicacoes .setas button").nth(1)
    avancar.scroll_into_view_if_needed()
    avancar.evaluate("b => { b.click(); b.click(); }")
    pagina.wait_for_function(
        """() => {
            const [a, b] = document.querySelector('#posts').children;
            return Math.abs(document.querySelector('#posts').scrollLeft - 2 * (b.offsetLeft - a.offsetLeft)) < 3;
        }"""
    )


def test_setas_somem_quando_tudo_cabe(abrir):
    pagina = abrir()
    pagina.evaluate("document.querySelectorAll('#posts li:nth-child(n+3)').forEach(e => e.remove()); dispatchEvent(new Event('resize'))")
    assert not pagina.locator("#publicacoes .setas").is_visible()


# Fluxo do sistema assistido

CAMINHOS = {"completo": 11, "volta": 15, "direto": 3}
QUADROS_NA_MAO = """
    // o teste desenha cada quadro, de 60 ms, e assim não depende da velocidade da máquina
    let fila = [];
    let relogio = 0;
    window.requestAnimationFrame = (f) => fila.push(f);
    window.desenharQuadro = () => {
        const vez = fila;
        fila = [];
        relogio += 60;
        vez.forEach((f) => f(relogio));
    };
"""


@pytest.mark.parametrize("tela", [COMPUTADOR, CELULAR], ids=["computador", "celular"])
@pytest.mark.parametrize("caminho", CAMINHOS)
def test_caminho_do_fluxo_chega_ao_fim(abrir, tela, caminho):
    pagina = abrir(tela=tela, inicio=QUADROS_NA_MAO, reduced_motion="no-preference")
    pagina.locator("#fluxo").scroll_into_view_if_needed()
    pagina.click(f"[data-m={caminho}]")
    assert pagina.get_attribute(f"[data-m={caminho}]", "aria-pressed") == "true"
    # a animação começa quando o navegador avisa que o fluxo está na tela
    pagina.wait_for_function("() => { desenharQuadro(); return document.querySelector('.fluxo .on'); }", polling=50)
    passos = pagina.evaluate(
        """() => {
            const desenho = [...document.querySelectorAll('.fluxo')].find((s) => s.clientWidth);
            const passos = [];
            for (let quadro = 0; quadro < 1000; quadro++) {
                const passo = desenho.querySelector('[data-n].on')?.dataset.n;
                const cheios = desenho.querySelectorAll('.tq.on').length;
                if (passo && passos.at(-1)?.[1] !== cheios) passos.push([passo, cheios]);
                if (passo === 'pub') return passos;
                desenharQuadro();
            }
            return passos;
        }"""
    )
    assert passos[-1] == ["pub", 16]
    assert len(passos) == CAMINHOS[caminho]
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


def test_fluxo_sem_largura_espera_e_depois_retoma(abrir):
    # A janela pode ficar um instante sem largura, como na troca de tela do painel do Chrome.
    # O abrir reprova se a animação quebrar nesses quadros.
    pagina = abrir(reduced_motion="no-preference")
    pagina.locator("#fluxo").scroll_into_view_if_needed()
    pagina.wait_for_function("document.querySelector('.f-larga .n.on')")
    antes = pagina.evaluate(
        """async () => {
            const desenhos = document.querySelectorAll('.fluxo');
            desenhos.forEach((d) => { d.style.display = 'none'; });
            for (let i = 0; i < 5; i += 1) await new Promise(requestAnimationFrame);
            const foto = document.querySelector('.f-larga').innerHTML;
            desenhos.forEach((d) => { d.style.display = ''; });
            return foto;
        }"""
    )
    pagina.wait_for_function("antes => document.querySelector('.f-larga').innerHTML !== antes", arg=antes)


def test_movimento_reduzido_comeca_parado_e_aceso(abrir):
    pagina = abrir()
    pagina.locator("#fluxo").scroll_into_view_if_needed()
    assert pagina.text_content(".f-pausa") == "Animar"
    assert pagina.evaluate("document.getAnimations().length") == 0
    pagina.click("[data-m=direto]")
    assert pagina.locator(".f-larga .l.on").count() == 2


# Teclado e página sem script


def test_tudo_se_alcanca_e_se_aciona_pelo_teclado(abrir, motor):
    pagina = abrir()
    # No Safari, por padrão, Tab pula os links. As setas acendem e apagam conforme o Tab rola o
    # carrossel, então são conferidas à parte, no fim.
    alvos = "button:not(.setas *)" if motor == "webkit" else "a, button:not(.setas *)"
    esperados = pagina.evaluate(
        """alvos => [...document.querySelectorAll('a, button')]
            .flatMap((e, i) => e.matches(alvos) && e.checkVisibility() ? [i] : [])""",
        alvos,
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
    pagina.focus("#publicacoes .setas button:last-child")
    pagina.keyboard.press("Enter")
    pagina.wait_for_function("document.getElementById('posts').scrollLeft > 0")
    pagina.evaluate("document.getElementById('posts').scrollLeft = 0")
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
