# Fluxo da página

O site tem uma tela só e conta a história profissional de Matheus Belmonte. Qualquer visitante acessa,
sem login, e a ação principal é rolar e ler.

No computador, a partir de 1080 px, a coluna da esquerda fica parada com foto, nome, cargo, frase,
ferramentas, menu e links, e o conteúdo rola à direita. Abaixo disso, a coluna vira o começo da página e o
menu não aparece. Foto, nome, cargo, cidade e frase cabem sem rolar em 360 x 640 e em 1366 x 768.

```mermaid
flowchart TD
    A[Apresentação] --> B[Bloco de código com as frentes de trabalho]
    B --> C[Projetos]
    C --> D[Trajetória]
    D --> E[Formação]
    E --> F[Publicações]
    F --> G[Feedbacks]
    A -.->|menu ou frente de trabalho| C
    C -.->|abrir projeto| H[GitHub]
    E -.->|ver certificado| I[Google Drive]
    F -.->|abrir publicação| J[LinkedIn]
    G -.->|abrir perfil de quem escreveu| J
    A -.->|deixar um feedback| K[Janela do formulário]
    G -.->|deixar um feedback| K
```

## Ações

| Ação | Resultado |
|---|---|
| Item do menu | vai à seção. O menu marca a seção que está sendo lida, até a última |
| Frente de trabalho no bloco de código | vai à seção que comprova aquela frente |
| Botões do fluxo do sistema assistido | trocam o caminho mostrado, e o botão ao lado pausa ou retoma |
| Setas do carrossel | avançam um item. No fim, a seta apaga. Arrastar e usar o teclado também funcionam |
| Link de projeto ou publicação | abre na mesma aba, e o voltar do navegador retorna à página |
| Ver certificado | abre o arquivo em outra aba, só para leitura |
| Ícone no cartão de feedback | abre em outra aba o LinkedIn de quem escreveu, se a pessoa informou |
| Botão de tema | alterna claro e escuro, e a escolha é lembrada |
| Deixar um feedback | abre a janela sobre a página, que para de rolar enquanto ela está aberta |

## Formulário de feedback

Nome, feedback e autorização são obrigatórios. De onde se conhecem, cargo e empresa, e LinkedIn são
opcionais. O feedback tem até 400 caracteres, com contador.

| Situação | O que acontece |
|---|---|
| Falta um obrigatório | nada é enviado, o motivo aparece junto do campo e o foco vai para o primeiro que falta |
| Janela fechada sem enviar | o que foi escrito fica guardado no navegador da pessoa |
| Enviando | o botão fica desativado, para não enviar duas vezes |
| Enviado | a janela agradece, e o rascunho é apagado |
| Limite do dia atingido | a janela mantém o texto e pede para tentar no dia seguinte |
| Falha no envio | a janela avisa, mantém o texto e permite tentar de novo |
| Janela fechada durante o envio | o resultado aparece quando a pessoa abre de novo |
| Escape ou Cancelar | fecha, e o foco volta ao botão que abriu |

Um feedback só aparece na página depois de aprovado por Matheus Belmonte.

## Estados da página

| Situação | O que acontece |
|---|---|
| Carregando | o conteúdo já vem no HTML, por isso não há tela de espera |
| Sem JavaScript | o conteúdo e os links aparecem. Somem o botão de tema, os controles do fluxo e o botão de feedback |
| Movimento reduzido | o fluxo começa parado e a rolagem é imediata |
| Menos de cinco publicações | aparecem as que houver |
| Nenhuma publicação | a seção e o item do menu somem |
| Nenhum feedback aprovado | a seção e o item do menu somem, e o botão do menu lateral continua |
| Janela muito baixa | a foto some e a coluna passa a rolar, para nenhum link ficar fora do alcance |
| Destino externo fora do ar | o erro é do outro site, e o voltar retorna à página |
| Endereço que não existe | aparece a página de erro, com o link para a inicial |
