# Portfólio do Matheus Belmonte

Código da página `bellmonte.github.io`, ainda em construção. É uma página estática, gerada em Python com
Jinja, sem banco e sem custo mensal.

## Como subir

Precisa só do [uv](https://docs.astral.sh/uv/), que instala o Python e as dependências.

```
uv run gerar.py --servir
```

A página abre em `http://127.0.0.1:8000`. Os testes usam os motores do Chrome, do Firefox e do
Safari, que se instalam uma vez:

```
uv run playwright install chromium firefox webkit
uv run pytest
```

## Como mudar o conteúdo

Cada tipo de conteúdo tem um arquivo em `conteudo/`, e o layout não muda.

| Para mudar | Arquivo |
|---|---|
| apresentação, ferramentas, links e bloco de código | `pagina.toml` |
| projetos | `projetos.toml` |
| fases da trajetória | `trajetoria.toml` |
| formação e certificados | `formacao.toml` |
| publicações do LinkedIn | `publicacoes.toml` |

Para acrescentar um item, copie um bloco do mesmo arquivo e troque os valores. Imagem nova vai em
`estatico/img/`. Antes de publicar, confira:

```
uv run gerar.py --validar
```

Se mudar nome, cargo ou foto, redesenhe a prévia do link e o ícone com `uv run imagens.py`.

Se algo estiver errado, a mensagem diz o arquivo, o item e o campo, e a página não é gerada.

## Antes do primeiro commit

```
git config core.hooksPath .githooks
```

Isso liga a trava que barra segredo e arquivo sensível.

## Licença

O código é MIT, em [LICENSE](LICENSE). Textos, foto, imagens e documentos são reservados, em
[LICENSE-CONTEUDO](LICENSE-CONTEUDO).
