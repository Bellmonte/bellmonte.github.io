from datetime import datetime

import pytest

import gerar
from conftest import EXEMPLO

from gerar import RAIZ, ConteudoInvalido, ler_conteudo, organizar
from validacao import validar


@pytest.fixture
def conteudo():
    return ler_conteudo(EXEMPLO)


@pytest.mark.parametrize("pasta", [RAIZ / "conteudo", EXEMPLO], ids=["da página", "de exemplo"])
def test_conteudo_do_repositorio_esta_valido(pasta):
    assert validar(ler_conteudo(pasta), RAIZ) == []


def mudar(arquivo, chave, posicao, **campos):
    """Troca campos de um item. O valor None apaga o campo."""

    def aplicar(conteudo):
        item = conteudo[arquivo][chave][posicao] if chave else conteudo[arquivo]
        for campo, valor in campos.items():
            if valor is None:
                item.pop(campo, None)
            else:
                item[campo] = valor

    return aplicar


projeto = lambda **c: mudar("projetos", "projeto", 1, **c)  # noqa: E731
publicacao = lambda **c: mudar("publicacoes", "publicacao", 0, **c)  # noqa: E731
formacao = lambda **c: mudar("formacao", "formacao", 0, **c)  # noqa: E731
fase = lambda **c: mudar("trajetoria", "fase", 1, **c)  # noqa: E731
pagina = lambda **c: mudar("pagina", None, 0, **c)  # noqa: E731

ERROS = {
    "campo que falta": (projeto(url=None), 'projetos.toml, item "nexo", campo "url": falta preencher'),
    "campo vazio": (projeto(titulo="  "), 'item "nexo", campo "titulo": está vazio'),
    "opcional vazio": (projeto(imagem_alt=""), 'item "nexo", campo "imagem_alt": está vazio'),
    "campo desconhecido": (projeto(cor="azul"), 'item "nexo", campo "cor": campo desconhecido'),
    "texto no lugar de número": (projeto(ordem="2"), 'campo "ordem": precisa ser número inteiro'),
    "true no lugar de número": (projeto(ordem=True), 'campo "ordem": precisa ser número inteiro'),
    "texto no lugar de sim ou não": (projeto(visivel="sim"), 'campo "visivel": precisa ser true ou false'),
    "lista com item vazio": (projeto(tecnologias=["SQL", ""]), 'campo "tecnologias": precisa ser uma lista'),
    "data com hora": (publicacao(publicado_em=datetime(2026, 1, 1)), 'campo "publicado_em": precisa ser data'),
    "link sem https": (projeto(url="http://github.com/x"), 'campo "url": o link precisa começar com https'),
    "javascript": (projeto(url="javascript:alert(1)"), 'campo "url": o link precisa começar com https'),
    "domínio parecido": (projeto(url="https://github.com.golpe.io/x"), 'campo "url": domínio não permitido'),
    "domínio com usuário": (projeto(url="https://github.com@golpe.io/x"), 'campo "url": domínio não permitido'),
    "link quebrado": (projeto(url="https://[x"), 'campo "url": link inválido'),
    "post fora do LinkedIn": (publicacao(url="https://github.com/x"), 'campo "url": domínio não permitido'),
    "certificado fora do Drive": (formacao(certificado="https://github.com/x"), 'campo "certificado": domínio'),
    "id repetido entre arquivos": (publicacao(id="nexo"), 'item "nexo", campo "id": "nexo" está repetido'),
    "id com nome de seção": (projeto(id="formacao"), '"formacao" está repetido'),
    "id com espaço": (projeto(id="meu projeto"), 'campo "id": use só letra minúscula'),
    "link repetido": (projeto(url="https://github.com/Bellmonte/sistema-assistido"), 'campo "url": "https'),
    "ordem repetida": (projeto(ordem=1), 'campo "ordem": "1" está repetido'),
    "imagem que não existe": (projeto(imagem="nada.jpg"), 'arquivo "nada.jpg" não existe'),
    "imagem fora da pasta": (projeto(imagem="../../README.md"), "não existe em estatico/img"),
    "imagem que não é JPEG": (projeto(imagem="icone-48.png"), 'arquivo "icone-48.png" precisa ser JPEG'),
    "imagem sem descrição": (projeto(imagem_alt=None), 'campo "imagem_alt": descreva a imagem'),
    "imagem e figura": (projeto(figura="modelo-estrela"), "use imagem ou figura"),
    "publicação sem imagem nem frase": (publicacao(imagem=None), "preencha imagem ou frase"),
    "publicação com os dois": (publicacao(frase="oi"), "preencha imagem ou frase"),
    "fim antes do início": (fase(fim=2010), 'campo "fim": vem antes do início'),
    "estado desconhecido": (formacao(estado="feita"), 'campo "estado": use "concluida"'),
    "concluída sem ano": (formacao(ano=None), 'campo "ano": formação concluída'),
    "página sem frase": (pagina(frase=None), 'pagina.toml, campo "frase": falta preencher'),
    "link do resumo": (pagina(resumo_trajetoria=["[x](#sumiu)"]), 'link "#sumiu" não existe'),
    "arquivo que falta": (lambda c: c.pop("formacao"), "formacao.toml: o arquivo não existe"),
    "arquivo a mais": (lambda c: c.update(extra={}), "extra.toml: arquivo desconhecido"),
    "bloco com nome errado": (lambda c: c["projetos"].update(projetoo=[]), 'campo "projetoo": campo desconhecido'),
    "colchete simples": (lambda c: c["projetos"].update(projeto={"id": "x"}), "precisa começar com [[projeto]]"),
    "frente sem destino": (
        lambda c: c["pagina"]["codigo"]["frente"][0].update(ancora="sumiu"),
        'item "engenharia_de_dados", campo "ancora": "sumiu" não existe',
    ),
    "frente para projeto escondido": (
        lambda c: c["projetos"]["projeto"][2].update(visivel=False),
        'item "bi_e_analise", campo "ancora": "power-bi" não existe',
    ),
}


@pytest.mark.parametrize(("estragar", "esperado"), ERROS.values(), ids=ERROS.keys())
def test_erro_aponta_arquivo_item_e_campo(conteudo, estragar, esperado):
    estragar(conteudo)
    erros = validar(conteudo, RAIZ)
    assert any(esperado in erro for erro in erros), erros


def test_lista_todos_os_erros_de_uma_vez(conteudo):
    projeto(url=None)(conteudo)
    publicacao(titulo="")(conteudo)
    assert len(validar(conteudo, RAIZ)) == 2


def test_projeto_novo_e_valido_entra(conteudo):
    novo = {"id": "novo", "titulo": "Novo", "resumo": "Um projeto.", "url": "https://github.com/x/y", "ordem": 9}
    conteudo["projetos"]["projeto"].append(novo | {"visivel": True})
    assert validar(conteudo, RAIZ) == []
    assert organizar(conteudo)["projetos"][-1]["id"] == "novo"


def test_ordem_nao_depende_da_posicao_no_arquivo(conteudo):
    conteudo["projetos"]["projeto"].reverse()
    conteudo["trajetoria"]["fase"].reverse()
    dados = organizar(conteudo)
    assert [p["id"] for p in dados["projetos"]] == ["sistema-assistido", "nexo", "power-bi"]
    assert [f["id"] for f in dados["fases"]] == ["fase-atual", "fase-meio", "fase-inicio"]


def test_mostra_as_cinco_publicacoes_visiveis_mais_recentes(conteudo):
    publicacao(visivel=False)(conteudo)
    conteudo["publicacoes"]["publicacao"].reverse()
    ids = [p["id"] for p in organizar(conteudo)["publicacoes"]]
    assert ids == ["post-2", "post-3", "post-4", "post-5", "post-6"]
    publicacao(visivel=True)(conteudo)  # agora a posição 0 é a mais antiga
    conteudo["publicacoes"]["publicacao"][-1]["visivel"] = True
    assert [p["id"] for p in organizar(conteudo)["publicacoes"]] == ["post-1", *ids[:4]]


def test_conteudo_invalido_mantem_a_versao_anterior(tmp_path, monkeypatch, conteudo):
    site = tmp_path / "site"
    gerar.gerar(site)
    antes = (site / "index.html").read_bytes()
    projeto(url=None)(conteudo)
    monkeypatch.setattr(gerar, "ler_conteudo", lambda: conteudo)
    with pytest.raises(ConteudoInvalido, match="nexo"):
        gerar.gerar(site)
    assert (site / "index.html").read_bytes() == antes


def test_toml_quebrado_diz_qual_arquivo(tmp_path):
    (tmp_path / "projetos.toml").write_text("[[projeto]\n", encoding="utf-8")
    with pytest.raises(ConteudoInvalido, match="projetos.toml"):
        ler_conteudo(tmp_path)
