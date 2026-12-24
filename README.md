# Portfólio do Matheus Belmonte

Código da página `bellmonte.github.io`, ainda em construção. É uma página estática, gerada em Python com
Jinja, sem banco e sem custo mensal.

## Como subir

Precisa só do [uv](https://docs.astral.sh/uv/), que instala o Python e as dependências.

```
uv run gerar.py --servir
```

A página abre em `http://127.0.0.1:8000`. Para rodar os testes:

```
uv run pytest
```

## Antes do primeiro commit

```
git config core.hooksPath .githooks
```

Isso liga a trava que barra segredo e arquivo sensível.

## Licença

O código é MIT, em [LICENSE](LICENSE). Textos, foto, imagens e documentos são reservados, em
[LICENSE-CONTEUDO](LICENSE-CONTEUDO).
