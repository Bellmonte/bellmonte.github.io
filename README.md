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

Acesse `http://127.0.0.1:8000`. Se a porta estiver ocupada, use `--porta 8001`. Depois de mudar o
conteúdo, rode `uv run gerar.py` em outro terminal e recarregue. Os testes levam cerca de um minuto e usam os
motores do Chrome, do Firefox e do Safari, que se instalam uma vez, fora da pasta do projeto:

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
`estatico/img/`, em JPEG. A de publicação tem 800 x 1000. A página mostra as cinco publicações mais recentes. Antes de publicar, confira:

```
uv run gerar.py --validar
```

Se mudar nome, cargo ou foto, redesenhe a prévia do link e o ícone com `uv run imagens.py`, que usa o
Chromium instalado para os testes.

Se algo estiver errado, a mensagem diz o arquivo, o item e o campo, e a página não é gerada.

## Feedbacks

A janela "Deixar um feedback" envia para uma planilha privada do Google, sem custo. Só o que for aprovado
lá aparece na página, na atualização diária ou na hora, pelo GitHub. O texto não entra no repositório. O
[planilha/LEIA-ME.md](planilha/LEIA-ME.md) explica como instalar, aprovar e retirar. Sem o campo
`envio_de_feedback` em `pagina.toml`, o botão não aparece. Na sua máquina, a página sai sem os feedbacks, a
não ser com `uv run gerar.py --feedbacks`.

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
ar. Se algo falhar, a versão anterior continua publicada, inclusive quando a planilha não responde.
Para publicar sem depender dela, rode **Atualizar feedbacks** com a opção **Publicar sem nenhum feedback**.

## Licença

O código é MIT, em [LICENSE](LICENSE). Textos, foto, imagens e documentos são reservados, em
[LICENSE-CONTEUDO](LICENSE-CONTEUDO).
