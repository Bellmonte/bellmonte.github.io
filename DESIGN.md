# Design da página

## Tom

Direto, sóbrio e pessoal. A página é o portfólio de quem desenvolve em dados, e não deve parecer página
de venda, modelo pronto nem painel de sistema.

## Cores

Os componentes usam sempre o nome do token. O valor existe só na folha de estilo e nesta tabela.

| Token | Claro | Escuro | Papel |
|---|---|---|---|
| `fundo` | `#f5f7fa` | `#0a1320` | fundo da página e dos campos |
| `papel` | `#ffffff` | `#111e30` | cartão, janela e botão neutro |
| `tinta` | `#101c2f` | `#eef3f9` | título e texto forte |
| `texto` | `#46556b` | `#a3b3c7` | texto corrido e ícones |
| `linha` | `#d9e0ea` | `#22334a` | borda e divisória |
| `campo` | `#7a8aa0` | `#7a8aa0` | borda de campo e de opção |
| `acento` | `#0b5cc4` | `#6db3ff` | link, foco, seção atual |
| `acento-fundo` | `#e3edfa` | `#15304f` | fundo de etiqueta |
| `botao` | `#0b5cc4` | `#0b5cc4` | botão principal, com texto branco |
| `erro-texto` | `#b42318` | `#ff9d94` | mensagem de erro |
| `erro-borda` | `#d92d20` | `#ff9d94` | contorno do que falta |

O fluxo do sistema assistido fica sobre painel escuro nos dois temas, com uma cor por zona: `entender`
`#6db3ff`, `construir` `#ff9a85`, `fechar` `#5fd6a2` e `aprovacao` `#ffbf5e`. O bloco de código usa a
mesma família no escuro e versões mais fechadas no claro: palavra-chave `#b3371b`, nome `#0b5cc4`, texto
`#0b6b45`, função `#8a5200` e comentário `#5a6a80`.

Contraste mínimo de 4,5 para texto e de 3 para borda de campo e foco. Cor nunca é o único sinal: erro tem
texto, seção atual tem marcador cheio e opção marcada tem peso maior.

## Tipografia

Instrument Sans, de licença OFL, servida pelo próprio site, com Segoe UI e Arial de reserva. O bloco de
código usa a monoespaçada do sistema.

| Uso | Tamanho | Peso |
|---|---|---|
| Nome | de 2,4 a 3,1 rem | 650 |
| Título de seção | de 1,75 a 2,25 rem | 650 |
| Título de projeto | 1,5 rem | 650 |
| Resumo da trajetória | 1,1875 rem | 400 |
| Texto corrido | 1,0625 rem, linha de 1,6 | 400 |
| Apoio | 0,875 a 0,9375 rem | 400 a 600 |

Nome e títulos de seção levam espaçamento de -0,03em e linha de 1,08. Texto corrido tem no máximo 62
caracteres por linha.

## Grade

| Largura | Comportamento |
|---|---|
| até 639 px | uma coluna, ferramentas em duas linhas de quatro |
| 640 a 1079 px | uma coluna, ano ao lado do texto, destaques lado a lado |
| 1080 px ou mais | coluna fixa de 310 a 370 px e conteúdo rolando. Página de até 1400 px |
| 2200 px ou mais | letra 25% maior, coluna de 460 px e página de até 1840 px |

Entre seções, de 56 a 104 px. Dentro de cartão, de 20 a 32 px. Altura até 820 px compacta a coluna, e até
640 px esconde a foto. A coluna rola quando não cabe.

## Forma

Cantos de 18 a 20 px em cartão e janela, 16 px em foto e imagem de publicação, 14 px no bloco de código,
de 10 a 12 px em botão e campo, e 8 px em etiqueta. As opções do formulário são arredondadas por inteiro.
Não há sombra: o que separa é a borda de 1 px.

## Componentes

- **Botão principal.** Fundo `botao`, texto branco, 46 px de altura. Só existe um, o Enviar.
- **Botão neutro.** Borda `linha`, fundo transparente. Vale para feedback, tema, setas e Cancelar.
- **Campo.** Nome acima, exemplo em cinza dentro, borda `campo`. Opcional leva "(opcional)" no nome. Erro
  leva contorno e frase logo abaixo, dizendo o que fazer.
- **Opção.** Marca mais de uma. Marcada ganha fundo, contorno e peso.
- **Cartão.** Texto comprido quebra dentro dele, nunca vaza.
- **Carrossel.** Setas à direita, abaixo dos itens. Somem quando tudo cabe.
- **Menu.** Linha vertical com um marcador por seção, cheio na atual.
- **Link de certificado.** "Ver certificado", à direita da formação.
- **Prévia do link.** 1200 x 630, no escuro, com foto, nome, cargo e temas. Sai de `imagens.py`.
- **Ícone da aba.** As iniciais em branco sobre `botao`.
- **Página de erro.** Mesmo estilo, com uma frase e o caminho para a página inicial.
- **Foco.** Contorno de 3 px em `acento` em tudo que é clicável.
- **Alvo de toque.** Pelo menos 44 px no celular. No computador com janela baixa, o menu desce a 33 px.

## Movimento

Só o fluxo do sistema assistido se move sozinho, e ele tem botão de pausar. Mudança de cor dura 0,15 s.
Com a preferência de movimento reduzido, o fluxo começa parado e a rolagem é imediata.

## Faça

1. Escrever como quem conversa, com fato simples.
2. Pôr nome e descrição do projeto antes da imagem ou do fluxo.
3. Conferir todo componente nos dois temas.
4. Dar nome acessível a todo ícone.
5. Usar imagem própria, com tamanho declarado.

## Não faça

1. Texto em gradiente, brilho ou vidro fosco.
2. Cartão dentro de cartão.
3. Barra de janela com três bolinhas no bloco de código.
4. Contador de números, mural de logos ou nota de habilidade em porcentagem.
5. Azul de destaque em mais de um botão.

## Lacunas

O formulário e a lista de feedbacks estão desenhados aqui e ainda não existem na página.

Falta desenhar os estados "enviando", "enviado" e "falhou" do formulário.
