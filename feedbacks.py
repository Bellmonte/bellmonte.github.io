"""Lê da planilha os feedbacks aprovados, na hora de gerar a página.

Nenhuma mensagem daqui mostra o texto recebido, porque o registro da execução no GitHub é público.
"""

import http.client
import json
import re
import time
import urllib.parse
import urllib.request

LIMITES = {"nome": 80, "texto": 400, "lugar": 200, "cargo": 120, "perfil": 200}
SEM_SENTIDO = "Outro lugar"  # opção da janela que, no cartão, não diz nada a quem lê
TENTATIVAS = 3
PERFIL = re.compile(r"(?:https?://)?(?:[a-z]{1,3}\.)?linkedin\.com/in/([\w%-]{3,150})(?:[/?#].*)?", re.IGNORECASE)
# meio emoji, caractere de controle e o que inverte a ordem do texto na tela
PROIBIDOS = re.compile(r"[\x00-\x09\x0b-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069\ud800-\udfff]")


class FeedbackIndisponivel(Exception):
    pass


def ler_aprovados(endereco: str) -> list[dict]:
    falha = None
    for tentativa in range(TENTATIVAS):
        if tentativa:
            time.sleep(5 * tentativa)
        try:
            with urllib.request.urlopen(endereco, timeout=30) as resposta:
                return conferir_resposta(resposta.read(3_000_000))
        except (OSError, http.client.HTTPException) as erro:
            falha = FeedbackIndisponivel(f"a planilha não respondeu ({type(erro).__name__})")
        except FeedbackIndisponivel as erro:
            falha = erro
    raise falha


def conferir_resposta(corpo: bytes) -> list[dict]:
    """Só passa o formato combinado. Campo a mais também para tudo, para nada privado chegar à página."""
    try:
        resposta = json.loads(corpo)
    except ValueError:
        raise FeedbackIndisponivel("a resposta da planilha não é JSON") from None
    if not isinstance(resposta, dict) or resposta.get("ok") is not True:
        raise FeedbackIndisponivel("a planilha devolveu falha")
    feedbacks = resposta.get("feedbacks")
    if not isinstance(feedbacks, list):
        raise FeedbackIndisponivel("a resposta da planilha veio sem a lista")
    for posicao, item in enumerate(feedbacks, 1):
        if not isinstance(item, dict) or item.keys() != LIMITES.keys():
            raise FeedbackIndisponivel(f"feedback {posicao}: campos diferentes do combinado")
        for campo, limite in LIMITES.items():
            if not isinstance(item[campo], str) or len(item[campo]) > limite:
                raise FeedbackIndisponivel(f'feedback {posicao}: campo "{campo}" fora do limite')
        if any(PROIBIDOS.search(valor) for valor in item.values()):
            raise FeedbackIndisponivel(f"feedback {posicao}: caractere que não pode ir para a página")
        if not item["nome"].strip() or not item["texto"].strip():
            raise FeedbackIndisponivel(f"feedback {posicao}: sem nome ou sem texto")
    return [item | {"lugar": sem_outro_lugar(item["lugar"]), "perfil": link_do_perfil(item["perfil"])} for item in feedbacks]


def sem_outro_lugar(lugar: str) -> str:
    return ", ".join(parte for parte in lugar.split(", ") if parte != SEM_SENTIDO)


def link_do_perfil(perfil: str) -> str:
    """O endereço é refeito a partir do nome do perfil. O que não é perfil do LinkedIn fica sem link."""
    achado = PERFIL.fullmatch(perfil.strip())
    if not achado:
        return ""
    return f"https://www.linkedin.com/in/{urllib.parse.quote(urllib.parse.unquote(achado[1]), safe='')}"
