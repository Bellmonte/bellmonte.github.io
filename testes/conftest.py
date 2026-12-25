import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

import pytest
from playwright.sync_api import sync_playwright

from gerar import RAIZ, gerar

EXEMPLO = RAIZ / "testes" / "exemplo"
COMPUTADOR = {"width": 1366, "height": 768}
CELULAR = {"width": 390, "height": 844}


class Silencioso(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


@pytest.fixture(scope="session")
def endereco(tmp_path_factory):
    site = gerar(tmp_path_factory.mktemp("saida") / "site").parent
    servidor = ThreadingHTTPServer(("127.0.0.1", 0), partial(Silencioso, directory=site))
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{servidor.server_port}/"
    servidor.shutdown()


@pytest.fixture(scope="session")
def motores():
    """Cada navegador abre uma vez só, quando o primeiro teste precisa dele."""
    abertos = {}
    with sync_playwright() as p:

        def pegar(nome):
            if nome not in abertos:
                abertos[nome] = getattr(p, nome).launch()
            return abertos[nome]

        yield pegar
        for navegador in abertos.values():
            navegador.close()


@pytest.fixture(params=["chromium", "firefox", "webkit"])
def motor(request):
    return request.param


@pytest.fixture
def abrir(motores, motor, endereco):
    """Abre a página e, no fim do teste, confere que nada deu erro, gravou cookie nem saiu do site."""
    contextos, erros, pedidos = [], [], []

    def _abrir(tela=COMPUTADOR, inicio="", destino="", bloquear=None, **opcoes):
        contexto = motores(motor).new_context(viewport=tela, **({"reduced_motion": "reduce"} | opcoes))
        contextos.append(contexto)
        if inicio:
            contexto.add_init_script(inicio)
        if bloquear:
            contexto.route(bloquear, lambda rota: rota.abort())
        pagina = contexto.new_page()
        pagina.on("pageerror", lambda e: erros.append(str(e)))
        if not bloquear:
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
    assert [p for p in pedidos if not p.startswith((endereco, "data:"))] == []
