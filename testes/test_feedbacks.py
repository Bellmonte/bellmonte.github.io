"""Da leitura da planilha ao envio pela janela, com o Google sempre simulado."""

import http.client
import io
import json
import re
import threading
import urllib.request
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path

import axe_playwright_python
import pytest
from conftest import CELULAR, COMPUTADOR, EXEMPLO, Silencioso
from test_resistencia import MEDIR, TELAS

import feedbacks
import gerar
import validacao

ENVIO = "https://script.google.com/macros/s/exemplo/exec"
AXE = Path(axe_playwright_python.__file__).with_name("axe.min.js")
LONGA = "Pneumoultramicroscopicossilicovulcanoconiotico" * 8
APROVADOS = [
    {"nome": "Ana <b>Lima</b>", "texto": "Primeira linha.\nSegunda linha.", "cargo": "Analista, Empresa X", "lugar": "Trabalho", "perfil": "https://www.linkedin.com/in/ana-lima"},
    {"nome": "Beto", "texto": LONGA[:400], "cargo": "", "lugar": "", "perfil": ""},
    {"nome": LONGA[:80], "texto": "😀" * 200, "cargo": LONGA[:120], "lugar": "Trabalho, Faculdade, Cursos", "perfil": "https://www.linkedin.com/in/longa"},
    *[{"nome": f"Pessoa {n}", "texto": "Texto de exemplo.", "cargo": "", "lugar": "Cursos", "perfil": ""} for n in range(4)],
]


def resposta(itens):
    return json.dumps({"ok": True, "feedbacks": itens}).encode()


# Leitura da planilha


def test_resposta_no_formato_combinado_passa():
    assert feedbacks.conferir_resposta(resposta(APROVADOS)) == APROVADOS
    assert feedbacks.conferir_resposta(resposta([])) == []


@pytest.mark.parametrize(
    "corpo",
    [
        b"<html>erro do Google</html>", b"[]", b'{"ok": false}', b'{"ok": true}', b'{"ok": true, "feedbacks": {}}',
        resposta(["segredo"]), resposta([APROVADOS[1] | {"codigo": "segredo"}]), resposta([{"nome": "segredo"}]),
        resposta([APROVADOS[1] | {"nome": " "}]), resposta([APROVADOS[1] | {"texto": "segredo" * 100}]),
        resposta([APROVADOS[1] | {"cargo": 5}]), resposta([APROVADOS[1] | {"nome": "segredo\ud83d"}]),
        resposta([APROVADOS[1] | {"texto": "segredo\u202e"}]),
    ],
)  # fmt: skip
def test_resposta_fora_do_combinado_para_sem_mostrar_o_texto(corpo):
    with pytest.raises(feedbacks.FeedbackIndisponivel) as erro:
        feedbacks.conferir_resposta(corpo)
    assert "segredo" not in str(erro.value)


def test_tenta_de_novo_antes_de_desistir(monkeypatch):
    tentativas = []

    def abrir(endereco, timeout):
        tentativas.append(endereco)
        if len(tentativas) == 1:
            raise http.client.IncompleteRead(b"")
        if len(tentativas) == 2:
            return io.BytesIO(b"<html>erro do Google</html>")
        return io.BytesIO(resposta(APROVADOS))

    monkeypatch.setattr(feedbacks.time, "sleep", lambda _: None)
    monkeypatch.setattr(urllib.request, "urlopen", abrir)
    assert feedbacks.ler_aprovados(ENVIO) == APROVADOS
    monkeypatch.setattr(urllib.request, "urlopen", lambda *_, **__: (_ for _ in ()).throw(OSError("detalhe")))
    with pytest.raises(feedbacks.FeedbackIndisponivel, match="não respondeu"):
        feedbacks.ler_aprovados(ENVIO)


def test_falha_da_planilha_mantem_o_site_anterior(tmp_path, monkeypatch):
    destino = tmp_path / "site"
    gerar.gerar(destino)
    antes = (destino / "index.html").read_bytes()
    real = gerar.ler_conteudo
    monkeypatch.setattr(gerar, "ler_conteudo", lambda: real(EXEMPLO))
    monkeypatch.setattr(gerar, "ler_aprovados", lambda _: (_ for _ in ()).throw(feedbacks.FeedbackIndisponivel("x")))
    with pytest.raises(feedbacks.FeedbackIndisponivel):
        gerar.gerar(destino, com_feedbacks=True)
    assert (destino / "index.html").read_bytes() == antes


# HTML


def test_secao_mostra_so_o_que_veio_e_escapa():
    html = gerar.montar_html(gerar.ler_conteudo(EXEMPLO), feedbacks=APROVADOS)
    assert html.count('<li class="feedback">') == len(APROVADOS)
    assert "Ana &lt;b&gt;Lima&lt;/b&gt;" in html and "<b>Lima" not in html
    assert '<a href="#feedbacks">Feedbacks</a>' in html


def test_sem_aprovado_a_secao_some_e_o_botao_fica():
    html = gerar.montar_html(gerar.ler_conteudo(EXEMPLO))
    assert 'id="feedbacks"' not in html and "#feedbacks" not in html
    assert html.count('class="opinar"') == 1 and "<dialog" in html


def test_sem_endereco_de_envio_nao_existe_botao_nem_janela():
    conteudo = gerar.ler_conteudo(EXEMPLO)
    del conteudo["pagina"]["envio_de_feedback"]
    html = gerar.montar_html(conteudo)
    assert "opinar" not in html and "<dialog" not in html


def test_ids_da_pagina_estao_reservados():
    html = gerar.montar_html(gerar.ler_conteudo(EXEMPLO), feedbacks=APROVADOS)
    janela = html[html.index("<dialog") : html.index("</dialog>")]
    assert set(re.findall(r' id="([^"]+)"', janela)) <= validacao.RESERVADOS


@pytest.mark.parametrize("fim", ["home/projects/abc/edit", "macros/s/abc/dev", "macros/s/abc/exec?x=1", ""])
def test_so_aceita_o_endereco_do_app(fim):
    conteudo = gerar.ler_conteudo(EXEMPLO)
    conteudo["pagina"]["envio_de_feedback"] = f"https://script.google.com/{fim}"
    [erro] = validacao.validar(conteudo, gerar.RAIZ)
    assert "envio_de_feedback" in erro and "/exec" in erro


def test_limites_da_janela_da_planilha_e_da_leitura_sao_iguais():
    html = gerar.montar_html(gerar.ler_conteudo(EXEMPLO))
    codigo = (gerar.RAIZ / "planilha" / "Codigo.js").read_text(encoding="utf-8")
    janela = {n: int(m) for n, m in re.findall(r'name="(\w+)"[^>]*? maxlength="(\d+)"', html)}
    planilha = re.search(r"LIMITES = \{(.*?)\}", codigo).group(1)
    assert janela == {n: int(m) for n, m in re.findall(r"(\w+): (\d+)", planilha)}
    assert {k: v for k, v in feedbacks.LIMITES.items() if k != "lugar"} == janela
    lugares = re.findall(r'name="lugar" value="([^"]+)"', html)
    assert re.findall(r"'([^']+)'", re.search(r"LUGARES = \[(.*?)\]", codigo).group(1)) == lugares
    assert len(", ".join(lugares)) <= feedbacks.LIMITES["lugar"]
    assert feedbacks.SEM_SENTIDO in lugares


@pytest.mark.parametrize(
    ("lugar", "no_cartao"),
    [("Outro lugar", ""), ("Trabalho, Outro lugar", "Trabalho"), ("Trabalho, Cursos", "Trabalho, Cursos"), ("", "")],
)
def test_outro_lugar_nao_vai_para_o_cartao(lugar, no_cartao):
    corpo = json.dumps({"ok": True, "feedbacks": [{"nome": "Ana", "texto": "Texto", "cargo": "", "lugar": lugar, "perfil": ""}]})
    assert feedbacks.conferir_resposta(corpo.encode())[0]["lugar"] == no_cartao


PERFIS = [
    ("linkedin.com/in/ana-lima", "ana-lima"), ("https://m.linkedin.com/in/ana-lima", "ana-lima"), (" https://www.linkedin.com/in/ana-lima/ ", "ana-lima"),
    ("http://br.linkedin.com/in/ana-lima?utm_source=x", "ana-lima"), ("LinkedIn.com/in/Ana/details/", "Ana"),
    ("https://www.linkedin.com/in/jo%C3%A3o-silva", "jo%C3%A3o-silva"), ("linkedin.com/in/joão-silva", "jo%C3%A3o-silva"),
    ("", None), ("Ana Lima", None), ("javascript:alert(1)//linkedin.com/in/ana", None), ("linkedin.com", None),
    ("https://linkedin.com.golpe.com/in/ana", None), ("https://golpe.com/linkedin.com/in/ana", None),
    ("https://golpe.com@linkedin.com/in/ana", None), ("https://www.linkedin.com/company/empresa", None),
    ('linkedin.com/in/ana"onclick="x', None), ("ana@exemplo.com", None), ("51 90000-0000", None),
]  # fmt: skip


@pytest.mark.parametrize(("escrito", "nome"), PERFIS)
def test_so_perfil_do_linkedin_vira_link(escrito, nome):
    [item] = feedbacks.conferir_resposta(resposta([APROVADOS[1] | {"perfil": escrito}]))
    assert item["perfil"] == (f"https://www.linkedin.com/in/{nome}" if nome else "")


def test_icone_so_aparece_para_quem_informou_o_perfil():
    html = gerar.montar_html(gerar.ler_conteudo(EXEMPLO), feedbacks=APROVADOS)
    assert re.findall(r'class="perfil" href="([^"]+)"', html) == [a["perfil"] for a in APROVADOS if a["perfil"]]
    assert 'aria-label="LinkedIn de Ana &lt;b&gt;Lima&lt;/b&gt;, abre em nova aba"' in html


# Janela


@pytest.fixture(scope="module")
def exemplo(tmp_path_factory):
    """Página de exemplo com sete feedbacks inventados."""
    pasta = tmp_path_factory.mktemp("exemplo") / "site"
    gerar.gerar(pasta)
    html = gerar.montar_html(gerar.ler_conteudo(EXEMPLO), feedbacks=APROVADOS)
    (pasta / "index.html").write_text(html, encoding="utf-8")
    servidor = ThreadingHTTPServer(("127.0.0.1", 0), partial(Silencioso, directory=pasta))
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{servidor.server_port}/"
    servidor.shutdown()


class Janela:
    def __init__(self, pagina, enviados):
        self.pagina, self.enviados = pagina, enviados

    def abrir(self):
        self.pagina.locator(".opinar:visible").first.click()
        self.pagina.wait_for_selector("dialog[open]")

    def preencher(self, nome="Ana", texto="Bom de trabalhar."):
        self.pagina.fill("#nome", nome)
        self.pagina.fill("#texto", texto)
        self.pagina.check("#aceite")

    def enviar(self):
        self.pagina.click("dialog [type=submit]")

    def esperar_aviso(self, trecho):
        self.pagina.wait_for_function("t => document.querySelector('.aviso').textContent.includes(t)", arg=trecho)


@pytest.fixture
def janela(motores, motor, exemplo):
    contextos, erros = [], []

    def _janela(respostas=(), tela=COMPUTADOR, inicio="", **opcoes):
        fila, enviados = list(respostas), []
        contexto = motores(motor).new_context(viewport=tela, reduced_motion="reduce", **opcoes)
        contextos.append(contexto)
        if inicio:
            contexto.add_init_script(inicio)

        def google(rota):
            enviados.append(json.loads(rota.request.post_data))
            if (vez := fila.pop(0)) is None:
                rota.abort()
            else:
                rota.fulfill(body=vez if isinstance(vez, str) else json.dumps(vez), headers={"Access-Control-Allow-Origin": "*"})

        contexto.route("https://script.google.com/**", google)
        pagina = contexto.new_page()
        pagina.on("pageerror", lambda e: erros.append(str(e)))
        pagina.goto(exemplo)
        return Janela(pagina, enviados)

    yield _janela
    for contexto in contextos:
        contexto.close()
    assert erros == []


def test_faltando_obrigatorio_nada_sai_e_o_foco_vai_ao_primeiro(janela):
    j = janela()
    j.abrir()
    j.enviar()
    for campo, frase in (("nome", "Preencha"), ("texto", "Escreva"), ("aceite", "autorização")):
        assert frase in j.pagina.text_content(f"#erro-{campo}")
        assert j.pagina.get_attribute(f"#{campo}", "aria-invalid") == "true"
    assert j.pagina.evaluate("document.activeElement.id") == "nome"
    j.pagina.fill("#nome", "Ana")
    assert not j.pagina.is_visible("#erro-nome")
    j.pagina.fill("#texto", "   ")
    j.pagina.check("#aceite")
    j.enviar()
    assert j.pagina.evaluate("document.activeElement.id") == "texto" and j.enviados == []


def test_enviar_agradece_e_apaga_o_rascunho(janela):
    j = janela([{"ok": True}])
    j.abrir()
    j.preencher()
    j.pagina.locator(".lugares label").nth(1).click()
    j.enviar()
    j.pagina.wait_for_selector(".obrigado:visible")
    [enviado] = j.enviados
    assert re.fullmatch(r"[0-9a-f-]{36}", enviado.pop("codigo"))
    esperado = {"nome": "Ana", "texto": "Bom de trabalhar.", "cargo": "", "perfil": "", "lugar": ["Faculdade"]}
    assert enviado == esperado | {"aceite": True, "isca": ""}
    assert j.pagina.evaluate("localStorage.getItem('feedback-rascunho')") is None
    j.pagina.click(".obrigado button")
    j.abrir()
    assert j.pagina.is_visible("dialog form") and j.pagina.input_value("#nome") == ""
    assert not j.pagina.is_checked("#aceite")


@pytest.mark.parametrize("falha", [None, "<html>erro</html>", {"ok": False, "motivo": "falha"}, "null"], ids=str)
def test_falha_avisa_guarda_e_repete_o_mesmo_codigo(janela, falha):
    j = janela([falha, {"ok": True}])
    j.abrir()
    j.preencher()
    j.enviar()
    j.esperar_aviso("Não consegui enviar")
    assert j.pagina.input_value("#texto") == "Bom de trabalhar."
    j.pagina.reload()  # quem volta depois encontra o que escreveu
    j.abrir()
    assert j.pagina.input_value("#nome") == "Ana"
    j.pagina.check("#aceite")
    j.enviar()
    j.pagina.wait_for_selector(".obrigado:visible")
    # marcar o aceite de novo não muda a resposta
    assert j.enviados[0]["codigo"] == j.enviados[1]["codigo"]


def test_mudar_o_texto_depois_da_falha_e_outra_resposta(janela):
    j = janela([None, {"ok": True}])
    j.abrir()
    j.preencher()
    j.enviar()
    j.esperar_aviso("Não consegui enviar")
    j.pagina.fill("#texto", "Outro texto.")
    j.enviar()
    j.pagina.wait_for_selector(".obrigado:visible")
    assert j.enviados[0]["codigo"] != j.enviados[1]["codigo"]


def test_teto_do_dia_tem_aviso_proprio(janela):
    j = janela([{"ok": False, "motivo": "limite"}])
    j.abrir()
    j.preencher()
    j.enviar()
    j.esperar_aviso("amanhã")


def test_demora_trava_o_botao_e_desiste_no_prazo(janela):
    # o prazo de 45 s vira 4 s, com folga para máquina ocupada, e o Google nunca responde
    rapido = """
        const prazo = AbortSignal.timeout.bind(AbortSignal);
        AbortSignal.timeout = (ms) => { window.prazo = ms; return prazo(4000); };
        window.fetch = (url, { signal }) => new Promise((_, falhar) => {
            window.pedidos = (window.pedidos ?? 0) + 1;
            signal.addEventListener('abort', () => falhar(signal.reason));
        });
    """
    j = janela(inicio=rapido)
    j.abrir()
    j.preencher()
    j.enviar()
    assert j.pagina.is_disabled("dialog [type=submit]") and j.pagina.is_disabled("#texto")
    j.pagina.evaluate("document.querySelector('dialog form').requestSubmit()")
    j.esperar_aviso("Não consegui enviar")
    assert j.pagina.evaluate("[pedidos, prazo]") == [1, 45_000]
    assert j.pagina.is_enabled("dialog [type=submit]")


@pytest.mark.parametrize("certo", [True, False])
def test_resposta_com_a_janela_fechada_aparece_ao_reabrir(janela, certo):
    lento = """
        window.fetch = () => new Promise((responder) => {
            window.responder = (ok) => responder({ json: async () => ({ ok }) });
        });
    """
    j = janela(inicio=lento)
    j.abrir()
    j.preencher()
    j.enviar()
    j.pagina.keyboard.press("Escape")
    j.pagina.wait_for_selector("dialog", state="hidden")
    j.pagina.evaluate("ok => responder(ok)", certo)
    j.pagina.wait_for_function("!document.querySelector('dialog [type=submit]').disabled")
    j.abrir()
    if certo:
        assert j.pagina.is_visible(".obrigado") and not j.pagina.is_visible("dialog form")
    else:
        assert "Não consegui enviar" in j.pagina.text_content(".aviso") and j.pagina.input_value("#nome") == "Ana"
    j.pagina.locator("dialog [data-fechar]:visible").click()
    j.abrir()  # visto uma vez, o aviso não volta
    assert j.pagina.is_visible("dialog form") and j.pagina.text_content(".aviso") == ""


@pytest.mark.parametrize("fechar", ["Escape", "Cancelar"])
def test_fechar_guarda_o_texto_e_devolve_o_foco(janela, fechar):
    j = janela()
    botao = j.pagina.locator(".opinar:visible").first
    botao.focus()
    j.pagina.keyboard.press("Enter")
    j.pagina.fill("#texto", "Meio escrito")
    if fechar == "Escape":
        j.pagina.keyboard.press("Escape")
    else:
        j.pagina.click("text=Cancelar")
    j.pagina.wait_for_selector("dialog", state="hidden")
    assert botao.evaluate("b => b === document.activeElement")
    j.abrir()
    assert j.pagina.input_value("#texto") == "Meio escrito"


@pytest.mark.parametrize("rascunho", ["{", "null", "5", '{"nome": 5, "lugar": "x", "texto": "' + "a" * 900 + '"}'])
def test_rascunho_estragado_nao_quebra(janela, rascunho):
    j = janela(inicio=f"localStorage.setItem('feedback-rascunho', {json.dumps(rascunho)})")
    j.abrir()
    assert len(j.pagina.input_value("#texto")) <= 400


def test_sem_armazenamento_ainda_envia(janela):
    bloqueio = "Object.defineProperty(window, 'localStorage', { get() { throw new DOMException('bloqueado') } })"
    j = janela([{"ok": True}], inicio=bloqueio)
    j.abrir()
    j.preencher()
    j.enviar()
    j.pagina.wait_for_selector(".obrigado:visible")


def test_contador_para_em_400(janela):
    j = janela()
    j.abrir()
    j.pagina.click("#texto")
    j.pagina.evaluate("document.getElementById('texto').value = 'a'.repeat(399)")
    j.pagina.keyboard.type("bcd")
    assert j.pagina.text_content("#conta-texto") == "400 de 400 caracteres"


def test_menu_e_carrossel_dos_feedbacks(janela):
    j = janela()
    j.pagina.click(".menu a:text-is('Feedbacks')")
    j.pagina.wait_for_function("document.querySelector('.menu [aria-current]')?.textContent === 'Feedbacks'")
    j.pagina.locator("#feedbacks .setas button").nth(1).click()
    j.pagina.wait_for_function("document.getElementById('lista-feedbacks').scrollLeft > 0")
    assert j.pagina.locator(".opinar:visible").count() == 2


def test_nada_vaza_com_feedbacks_nem_com_a_janela_aberta(janela):
    j = janela()
    problemas = {}
    for aberta in (False, True):
        if aberta:
            j.abrir()
            j.enviar()  # com as frases de erro à mostra
        for largura, altura in TELAS:
            j.pagina.set_viewport_size({"width": largura, "height": altura})
            j.pagina.wait_for_timeout(50)
            achados = j.pagina.evaluate(MEDIR)
            if j.pagina.evaluate("[...document.querySelectorAll('.feedback, dialog')].some((e) => e.scrollWidth > e.clientWidth + 1)"):
                achados.append("cartão ou janela vazando")
            if aberta and not j.pagina.evaluate("(r => r.top >= 0 && r.bottom <= innerHeight)(document.querySelector('dialog').getBoundingClientRect())"):
                achados.append("janela maior que a tela")
            if achados:
                problemas[f"{largura}x{altura} {aberta}"] = achados
    assert problemas == {}


@pytest.mark.parametrize("motor", ["chromium"], indirect=True)
@pytest.mark.parametrize("sistema", ["light", "dark"])
@pytest.mark.parametrize("tela", [COMPUTADOR, CELULAR], ids=["computador", "celular"])
def test_acessibilidade_da_secao_e_da_janela(janela, tela, sistema):
    j = janela([{"ok": True}], tela=tela, color_scheme=sistema)
    j.pagina.add_script_tag(path=AXE)
    regras = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"]

    def conferir():
        resultado = j.pagina.evaluate("regras => axe.run(document, { runOnly: regras })", regras)
        assert [(v["id"], v["nodes"][0]["target"]) for v in resultado["violations"]] == []

    conferir()
    j.abrir()
    j.enviar()
    conferir()
    pequenos = j.pagina.evaluate(
        """[...document.querySelectorAll('dialog button, dialog label:has(input), dialog input:not([type=checkbox]), .opinar')]
            .filter((e) => e.checkVisibility() && e.getBoundingClientRect().height < 44).map((e) => e.outerHTML)"""
    )
    assert tela == COMPUTADOR or pequenos == []
    j.preencher()
    j.enviar()
    j.pagina.wait_for_selector(".obrigado:visible")
    conferir()


def test_sem_javascript_le_os_feedbacks_e_nao_ve_o_botao(janela):
    j = janela(java_script_enabled=False)
    assert j.pagina.locator(".feedback").first.is_visible()
    assert j.pagina.locator(".opinar:visible, dialog:visible").count() == 0
