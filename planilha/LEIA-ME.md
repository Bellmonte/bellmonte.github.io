# Planilha de feedbacks

O `Codigo.js` mora dentro de uma planilha privada do Google. Ele recebe o que a pessoa envia pela janela da
página e devolve só o que foi aprovado. Tem acesso àquela planilha e a mais nada.

## Contrato

**Envio, `POST` com texto JSON.**

| Campo | Regra |
|---|---|
| `nome` | obrigatório, até 80 caracteres |
| `texto` | obrigatório, até 400 |
| `aceite` | precisa ser `true` |
| `lugar` | lista, só com as opções da janela |
| `cargo` | até 120 |
| `perfil` | até 200. Vira o ícone do LinkedIn no cartão, se for um endereço `linkedin.com/in/` |
| `codigo` | único por resposta. Repetido, não grava outra linha |
| `isca` | vazio. Preenchido, é robô |

A resposta é `{"ok": true}` ou `{"ok": false, "motivo": "..."}`, com `invalido`, `ocupado`, `limite` ou
`falha`. O limite é de 40 envios por dia. Com 2.000 linhas, todo envio
responde `falha`, até alguém apagar as antigas.

**Leitura, `GET`.** Devolve `{"ok": true, "feedbacks": [...]}`, do mais novo para o mais antigo, com `nome`,
`texto`, `lugar`, `cargo` e `perfil`. O endereço é público, e por isso só sai dele o que foi aprovado.

## Aprovar e retirar

Qualquer pessoa pode preencher a janela com o nome de outra. Antes de aprovar, confirme com quem assina, por
um canal que você já usa com essa pessoa. O LinkedIn informado vira link na
página: confira se começa com `linkedin.com/in/` antes de abrir, e se é mesmo de quem assina.

Na coluna **Aprovado**, escolha **Sim** ou **Não**. Em branco, ainda não foi avaliado, e só o **Sim** vai
para a página. Ele entra na atualização diária, perto das 7h, ou na hora: no GitHub, em **Actions**, abra
**Atualizar feedbacks** e clique em **Run workflow**.

Para retirar, troque para **Não**, rode a atualização e confira se ela terminou em verde. Se a planilha
estiver fora do ar, marque **Publicar sem nenhum feedback** antes de rodar, o que tira todos.

Se a pessoa pedir para apagar, exclua a linha e rode a atualização do mesmo jeito. O histórico de versões do
Google ainda guarda o que foi excluído. Para eliminar de vez, copie a planilha, instale o script na cópia e
exclua a antiga, também da lixeira.

O GitHub desliga a rotina diária quando o repositório passa 60 dias sem mudança. Nesse caso, a própria tela
de **Atualizar feedbacks** mostra o botão para religar. Rodar o **Publicar** à mão também atualiza.

## Instalar

1. Crie uma planilha no Google, sem compartilhar com ninguém, e abra **Extensões**, **Apps Script**.
2. Cole o `Codigo.js`. Em **Configurações do projeto**, mostre o `appsscript.json` e cole o deste diretório.
3. Rode a função `preparar` e autorize o acesso, que é só à planilha.
4. Em **Implantar**, **Nova implantação**, escolha **App da Web**, executando como você e com acesso de
   **Qualquer pessoa**.
5. Copie o endereço que termina em `/exec` para `envio_de_feedback`, em `conteudo/pagina.toml`.

Mudou o código? Em **Gerenciar implantações**, edite a que existe e escolha **Nova versão**. Uma implantação
nova muda o endereço.
