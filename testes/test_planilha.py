"""O script da planilha, rodando no navegador com uma planilha de mentira."""

import json

import pytest
from test_feedbacks import PERFIS

from feedbacks import link_do_perfil
from gerar import RAIZ

PLANILHA_DE_MENTIRA = """
const guardadas = [];   // sem o cabeçalho
const menus = [];
const valor = (v) => (typeof v === 'string' && v.startsWith("'") ? v.slice(1) : v);
const aba = {
    getLastRow: () => guardadas.length + 1,
    getRange: (linha, coluna, linhas) => ({
        getValues: () => guardadas.slice(linha - 2, linha - 2 + linhas),
        setValues: ([l]) => {
            if (l.some((v) => typeof v === 'string' && v.startsWith('='))) throw new Error('virou fórmula');
            guardadas[linha - 2] = l.map(valor);
        },
        setDataValidation: (menu) => { menus[linha - 2] = menu; },
    }),
};
let trancada = false;
let relogio = new Date('2026-12-26T15:00:00Z');
const regra = (menu = {}) => ({
    requireValueInList: (opcoes, seta) => regra({ ...menu, opcoes, seta }),
    setAllowInvalid: (livre) => regra({ ...menu, livre }),
    build: () => menu,
});
const SpreadsheetApp = {
    getActiveSpreadsheet: () => ({ getSheetByName: () => aba }), flush: () => {}, newDataValidation: () => regra(),
};
const LockService = { getScriptLock: () => ({ tryLock: () => !trancada, releaseLock: () => {} }) };
const Utilities = {
    formatDate: (data, fuso) => new Intl.DateTimeFormat('en-CA', { timeZone: fuso, dateStyle: 'short' }).format(data),
};
const ContentService = {
    MimeType: { JSON: 'json' },
    createTextOutput: (texto) => ({ setMimeType: () => JSON.parse(texto) }),
};
"""
CODIGO = "00000000-0000-4000-8000-000000000001"
ENVIO = {"nome": "Ana", "texto": "Bom de trabalhar.", "lugar": ["Trabalho"], "cargo": "", "perfil": "", "codigo": CODIGO}


@pytest.fixture
def script(motores):
    pagina = motores("chromium").new_page()
    codigo = (RAIZ / "planilha" / "Codigo.js").read_text(encoding="utf-8")
    pagina.add_script_tag(content=PLANILHA_DE_MENTIRA + codigo)

    def enviar(corpo=None, **campos):
        corpo = json.dumps(ENVIO | {"aceite": True} | campos) if corpo is None else corpo
        return pagina.evaluate("corpo => doPost({ postData: { contents: corpo } })", corpo)

    enviar.rodar = pagina.evaluate
    yield enviar
    pagina.close()


def codigo(numero):
    return f"{numero:08x}-0000-4000-8000-000000000000"


def test_envio_valido_grava_uma_linha_sem_aprovar(script):
    assert script(cargo=" Analista ", perfil="linkedin.com/in/ana", lugar=["Cursos", "Trabalho"]) == {"ok": True}
    [linha] = script.rodar("guardadas.map((l) => [l[0], l[1] instanceof Date, ...l.slice(2)])")
    assert script.rodar("menus") == [{"opcoes": ["Sim", "Não"], "seta": True, "livre": False}]
    esperada = ["", True, "Ana", "Bom de trabalhar.", "Trabalho, Cursos", "Analista", "linkedin.com/in/ana", CODIGO]
    assert linha == esperada
    assert script.rodar("doGet()") == {"ok": True, "feedbacks": []}


def test_repetir_o_mesmo_codigo_nao_cria_outra_linha(script):
    assert script() == script() == {"ok": True}
    assert script.rodar("guardadas.length") == 1


@pytest.mark.parametrize(
    "campos",
    [
        {"aceite": False}, {"aceite": "true"}, {"nome": "  "}, {"texto": ""}, {"nome": "a" * 81}, {"texto": "a" * 401},
        {"cargo": "a" * 121}, {"perfil": "a" * 201}, {"nome": 5}, {"texto": None}, {"lugar": "Trabalho"},
        {"lugar": ["Lugar inventado"]}, {"codigo": "1"}, {"codigo": None}, {"codigo": [CODIGO]}, {"isca": "robô"},
    ],
    ids=str,
)  # fmt: skip
def test_envio_fora_da_regra_e_recusado(script, campos):
    assert script(**campos) == {"ok": False, "motivo": "invalido"}
    assert script.rodar("guardadas.length") == 0


@pytest.mark.parametrize("corpo", ["", "não é json", "null", "[]", "5", '{"nome":"' + "a" * 9000 + '"}'])
def test_corpo_estranho_e_recusado(script, corpo):
    assert script(corpo) == {"ok": False, "motivo": "invalido"}


def test_no_limite_exato_passa(script):
    assert script(nome="n" * 80, texto="t" * 400, cargo="c" * 120, perfil="p" * 200) == {"ok": True}


def test_formula_vira_texto(script):
    assert script(nome="=1+1", texto="+55", cargo="@x", perfil="-2") == {"ok": True}
    assert script.rodar("guardadas[0].slice(2, 7)") == ["=1+1", "+55", "Trabalho", "@x", "-2"]


def test_caractere_que_engana_ou_quebra_e_tirado(script):
    sujo = '{"nome":"A\\u202ena\\u0000","texto":"Linha 1\\nLinha 2 \\ud83d \\ud83d\\ude00","aceite":true,"codigo":"' + CODIGO + '"}'
    assert script(sujo) == {"ok": True}
    assert script.rodar("guardadas[0].slice(2, 4)") == ["Ana", "Linha 1\nLinha 2  😀"]


def test_planilha_cheia_nao_promete_amanha(script):
    script.rodar("() => { for (let i = 0; i < 2000; i++) guardadas.push([false, new Date(0), 'a', 'b', '', '', '', String(i)]); }")
    assert script() == {"ok": False, "motivo": "falha"}


def test_teto_do_dia_barra_e_no_dia_seguinte_volta(script):
    for n in range(40):
        assert script(codigo=codigo(n)) == {"ok": True}
    assert script(codigo=codigo(99)) == {"ok": False, "motivo": "limite"}
    assert script(codigo=codigo(5)) == {"ok": True}  # quem já enviou continua recebendo a confirmação
    script.rodar("guardadas.forEach((l) => { l[1] = new Date(Date.now() - 864e5 * 2); })")
    assert script(codigo=codigo(99)) == {"ok": True}


def test_planilha_ocupada_avisa(script):
    script.rodar("() => { trancada = true; }")
    assert script() == {"ok": False, "motivo": "ocupado"}


def test_so_o_aprovado_sai(script):
    for n in range(3):
        script(codigo=codigo(n), nome=f"Pessoa {n}", cargo="Cargo", perfil=f"linkedin.com/in/pessoa-{n}")
    script.rodar("() => { guardadas[0][0] = 'Sim'; guardadas[1][0] = 'Não'; guardadas[2][0] = 'Sim'; }")
    resposta = script.rodar("doGet()")
    comum = {"texto": "Bom de trabalhar.", "lugar": "Trabalho", "cargo": "Cargo"}
    esperados = [{"nome": f"Pessoa {n}", "perfil": f"linkedin.com/in/pessoa-{n}"} | comum for n in (2, 0)]
    assert resposta["feedbacks"] == esperados
    assert "Pessoa 1" not in json.dumps(resposta) and CODIGO[:8] not in json.dumps(resposta)
    script.rodar("() => { guardadas[2][0] = 'Não'; }")
    assert [f["nome"] for f in script.rodar("doGet().feedbacks")] == ["Pessoa 0"]


def test_endereco_publico_so_mostra_perfil_do_linkedin(script):
    for n, (escrito, _) in enumerate(PERFIS):
        script(codigo=codigo(n + 1), nome=f"Pessoa {n}", perfil=escrito, lugar=["Trabalho", "Outro lugar"])
    script.rodar("guardadas.forEach((l) => { l[0] = 'Sim'; })")
    lidos = script.rodar("doGet()")["feedbacks"][::-1]
    assert len(lidos) == len(PERFIS) and {f["lugar"] for f in lidos} == {"Trabalho"}
    assert [bool(f["perfil"]) for f in lidos] == [bool(nome) for _, nome in PERFIS]
    assert "90000" not in json.dumps(lidos) and "exemplo.com" not in json.dumps(lidos)
    # a página chega ao mesmo endereço partindo do que o script devolve
    esperados = [f"https://www.linkedin.com/in/{nome}" if nome else "" for _, nome in PERFIS]
    assert [link_do_perfil(f["perfil"]) for f in lidos] == esperados


def test_erro_do_google_vira_falha_sem_detalhe(script):
    script.rodar("() => { aba.getLastRow = () => { throw new Error('detalhe interno'); }; }")
    assert script() == {"ok": False, "motivo": "falha"}
