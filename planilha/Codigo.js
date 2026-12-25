/**
 * Recebe os feedbacks da página e devolve os aprovados.
 *
 * Mora dentro da planilha e só tem acesso a ela. O contrato e a instalação estão no LEIA-ME.md.
 * @OnlyCurrentDoc
 */

const ABA = 'Feedbacks';
const COLUNAS = ['Aprovado', 'Data', 'Nome', 'Feedback', 'De onde', 'Cargo e empresa', 'LinkedIn', 'Código'];
const DECISOES = ['Sim', 'Não']; // em branco, ainda não foi avaliado
const LIMITES = { nome: 80, texto: 400, cargo: 120, perfil: 200 };
const LUGARES = ['Trabalho', 'Faculdade', 'Cursos', 'Área de dados e IA', 'LinkedIn', 'Amizade', 'Outro lugar'];
const PERFIL = /^(?:https?:\/\/)?(?:[a-z]{1,3}\.)?linkedin\.com\/in\/([\p{L}\p{N}_%-]{3,150})(?:[/?#].*)?$/iu;
const POR_DIA = 40;
const NO_TOTAL = 2000;
const TAMANHO_DO_ENVIO = 8000;
// meio emoji, caractere de controle e o que inverte a ordem do texto na tela
const PROIBIDOS = /[\u0000-\u0009\u000b-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069\ud800-\udfff]/gu;

/** Roda uma vez, à mão, para criar a aba com o cabeçalho. */
function preparar() {
  const planilha = SpreadsheetApp.getActiveSpreadsheet();
  const aba = planilha.getSheetByName(ABA) || planilha.insertSheet(ABA, 0);
  aba.getRange(1, 1, 1, COLUNAS.length).setValues([COLUNAS]).setFontWeight('bold');
  aba.setFrozenRows(1);
  aba.setColumnWidth(4, 420);
  aba.getRange('C:G').setWrap(true); // o texto inteiro à vista antes de aprovar
}

function doPost(evento) {
  try {
    return responder(receber(evento && evento.postData ? evento.postData.contents : ''));
  } catch (erro) {
    console.error(erro);
    return responder({ ok: false, motivo: 'falha' });
  }
}

/** Só os aprovados, e só o que aparece na página. */
function doGet() {
  const feedbacks = linhas()
    .filter((l) => l[0] === DECISOES[0] && l[2] && l[3])
    .reverse()
    .map((l) => ({
      nome: String(l[2]),
      texto: String(l[3]),
      lugar: String(l[4]).split(', ').filter((parte) => parte !== 'Outro lugar').join(', '),
      cargo: String(l[5]),
      perfil: perfilDoLinkedin(String(l[6])),
    }));
  return responder({ ok: true, feedbacks });
}

/** Quem escreve outra coisa no campo, como um telefone, não pode ter isso exposto no endereço público. */
function perfilDoLinkedin(escrito) {
  const achado = escrito.trim().match(PERFIL);
  return achado ? `linkedin.com/in/${achado[1]}` : '';
}

function receber(corpo) {
  if (!corpo || corpo.length > TAMANHO_DO_ENVIO) return { ok: false, motivo: 'invalido' };
  let envio;
  try {
    envio = JSON.parse(corpo);
  } catch (erro) {
    return { ok: false, motivo: 'invalido' };
  }
  const dados = conferir(envio);
  if (!dados) return { ok: false, motivo: 'invalido' };

  // um envio por vez, para dois ao mesmo tempo não furarem o limite nem se repetirem
  const trava = LockService.getScriptLock();
  if (!trava.tryLock(15000)) return { ok: false, motivo: 'ocupado' };
  try {
    const existentes = linhas();
    if (existentes.some((l) => l[7] === dados.codigo)) return { ok: true };
    const hoje = dia(new Date());
    const deHoje = existentes.filter((l) => l[1] instanceof Date && dia(l[1]) === hoje).length;
    if (deHoje >= POR_DIA) return { ok: false, motivo: 'limite' };
    if (existentes.length >= NO_TOTAL) throw new Error('A planilha chegou ao limite de linhas');

    const aba = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(ABA);
    const linha = aba.getLastRow() + 1;
    aba.getRange(linha, 1, 1, COLUNAS.length).setValues([[
      '', new Date(), comoTexto(dados.nome), comoTexto(dados.texto), comoTexto(dados.lugar),
      comoTexto(dados.cargo), comoTexto(dados.perfil), comoTexto(dados.codigo),
    ]]);
    const menu = SpreadsheetApp.newDataValidation().requireValueInList(DECISOES, true).setAllowInvalid(false).build();
    aba.getRange(linha, 1).setDataValidation(menu);
    SpreadsheetApp.flush();
    return { ok: true };
  } finally {
    trava.releaseLock();
  }
}

/** Devolve os campos limpos, ou null se algo não passa. As regras são as mesmas da janela da página. */
function conferir(envio) {
  if (!envio || typeof envio !== 'object' || envio.aceite !== true) return null;
  if (envio.isca) return null; // campo escondido, que só robô preenche
  if (typeof envio.codigo !== 'string' || !/^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/.test(envio.codigo)) return null;
  const dados = { codigo: envio.codigo };
  for (const campo of Object.keys(LIMITES)) {
    const valor = envio[campo] === undefined ? '' : envio[campo];
    if (typeof valor !== 'string' || valor.length > LIMITES[campo]) return null;
    dados[campo] = valor.replace(PROIBIDOS, '').trim();
  }
  if (!dados.nome || !dados.texto) return null;
  const lugar = envio.lugar === undefined ? [] : envio.lugar;
  if (!Array.isArray(lugar) || !lugar.every((l) => LUGARES.includes(l))) return null;
  dados.lugar = LUGARES.filter((l) => lugar.includes(l)).join(', ');
  return dados;
}

function linhas() {
  const aba = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(ABA);
  const quantas = aba.getLastRow() - 1;
  return quantas > 0 ? aba.getRange(2, 1, quantas, COLUNAS.length).getValues() : [];
}

/** O apóstrofo faz a planilha guardar o valor como texto, e uma fórmula enviada nunca roda. */
function comoTexto(valor) {
  return valor ? `'${valor}` : '';
}

function dia(data) {
  return Utilities.formatDate(data, 'America/Sao_Paulo', 'yyyy-MM-dd');
}

function responder(resposta) {
  return ContentService.createTextOutput(JSON.stringify(resposta)).setMimeType(ContentService.MimeType.JSON);
}
