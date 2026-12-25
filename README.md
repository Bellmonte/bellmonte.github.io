# Portfólio do Matheus Belmonte

Código da página [bellmonte.github.io](https://bellmonte.github.io/). É uma página estática, gerada em Python com
Jinja, sem banco e sem custo mensal.

## Como subir

Precisa do Git e do [uv](https://docs.astral.sh/uv/), que instala o Python e as dependências.

```
git clone https://github.com/Bellmonte/bellmonte.github.io.git
cd bellmonte.github.io
uv run gerar.py --servir
```

A página abre em `http://127.0.0.1:8000`. Se a porta estiver ocupada, use `--porta 8001`. Depois de mudar o
conteúdo, pare com Ctrl+C e rode de novo. Os testes usam os motores do Chrome, do Firefox e do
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
`estatico/img/`, em JPEG. Antes de publicar, confira:

```
uv run gerar.py --validar
```

Se mudar nome, cargo ou foto, redesenhe a prévia do link e o ícone com `uv run imagens.py`.

Se algo estiver errado, a mensagem diz o arquivo, o item e o campo, e a página não é gerada.

## Antes do primeiro commit

```
git config core.hooksPath .githooks
git config portfolio.termos <caminho da lista>
```

A primeira linha liga as travas. No commit, elas barram segredo e arquivo sensível. No envio, barram os
termos de uma lista que fica fora do repositório, com uma expressão regular por linha. Sem a lista, nada é
enviado. Para testar, basta um arquivo com uma linha, como `\bnome-interno\b`.

## Publicação

Cada envio para `main` roda os testes no GitHub. Se passarem e o repositório for público, a página vai ao
ar. Se algo falhar, a versão anterior continua publicada.

## Licença

O código é MIT, em [LICENSE](LICENSE). Textos, foto, imagens e documentos são reservados, em
[LICENSE-CONTEUDO](LICENSE-CONTEUDO).
