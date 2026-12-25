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
    A -.->|menu ou frente de trabalho| C
    C -.->|abrir projeto| H[GitHub]
    E -.->|ver certificado| I[Google Drive]
    F -.->|abrir publicação| J[LinkedIn]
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
| Botão de tema | alterna claro e escuro, e a escolha é lembrada |

## Estados da página

| Situação | O que acontece |
|---|---|
| Carregando | o conteúdo já vem no HTML, por isso não há tela de espera |
| Sem JavaScript | o conteúdo e os links aparecem. Somem o botão de tema e os controles do fluxo |
| Movimento reduzido | o fluxo começa parado e a rolagem é imediata |
| Menos de cinco publicações | aparecem as que houver |
| Nenhuma publicação | a seção e o item do menu somem |
| Janela muito baixa | a foto some e a coluna passa a rolar, para nenhum link ficar fora do alcance |
| Endereço que não existe | aparece a página de erro, com o link para a inicial |
| Destino externo fora do ar | o erro é do outro site, e o voltar retorna à página |
