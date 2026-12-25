// Tudo aqui é acréscimo: sem este arquivo, a página continua inteira e legível.
const movimentoReduzido = matchMedia('(prefers-reduced-motion: reduce)');

function ligarTema() {
  const raiz = document.documentElement;
  const botao = document.getElementById('tema');
  const nomear = () => {
    const nome = raiz.dataset.tema === 'escuro' ? 'Usar tema claro' : 'Usar tema escuro';
    botao.setAttribute('aria-label', nome);
    botao.title = nome;
  };
  botao.addEventListener('click', () => {
    raiz.dataset.tema = raiz.dataset.tema === 'escuro' ? 'claro' : 'escuro';
    try {
      localStorage.setItem('tema', raiz.dataset.tema);
    } catch {
      // sem armazenamento, a escolha vale só nesta visita
    }
  });
  new MutationObserver(nomear).observe(raiz, { attributeFilter: ['data-tema'] });
  nomear();
  botao.hidden = false;
}

function ligarCarrossel(carrossel) {
  const trilho = carrossel.querySelector('.trilho');
  const setas = carrossel.querySelector('.setas');
  const [voltar, avancar] = setas.querySelectorAll('button');
  const FOLGA = 8;
  let destino = null; // para onde as setas estão levando, enquanto o trilho ainda anda
  let parada = 0;

  const atualizar = () => {
    const fim = trilho.scrollWidth - trilho.clientWidth;
    setas.hidden = fim < FOLGA;
    voltar.disabled = trilho.scrollLeft < FOLGA;
    avancar.disabled = trilho.scrollLeft > fim - FOLGA;
  };
  setas.addEventListener('click', (evento) => {
    const botao = evento.target.closest('button');
    const [primeiro, segundo] = trilho.children;
    if (!botao || !segundo) return;
    const passo = segundo.offsetLeft - primeiro.offsetLeft;
    const posicao = (destino ?? trilho.scrollLeft) / passo;
    // no fim, a posição pode ficar entre dois itens, e voltar para no anterior
    const item = botao.dataset.ir === '1' ? Math.floor(posicao + 0.1) + 1 : Math.ceil(posicao - 0.1) - 1;
    destino = Math.min(Math.max(item * passo, 0), trilho.scrollWidth - trilho.clientWidth);
    trilho.scrollTo({ left: destino, behavior: movimentoReduzido.matches ? 'auto' : 'smooth' });
  });
  trilho.addEventListener('scroll', () => {
    atualizar();
    clearTimeout(parada);
    parada = setTimeout(() => { destino = null; }, 150);
  }, { passive: true });

  // Link para um item do trilho: ele já fica no começo antes de a página descer, para não chegar cortado.
  const mostrar = (id) => {
    const item = [...trilho.children].find((e) => e.id && e.id === id);
    if (item) trilho.scrollTo({ left: item.offsetLeft - trilho.children[0].offsetLeft, behavior: 'instant' });
  };
  document.addEventListener('click', (evento) => {
    mostrar(evento.target.closest?.('a[href^="#"]')?.hash.slice(1));
  });
  mostrar(location.hash.slice(1));
  addEventListener('resize', atualizar);
  atualizar();
}

function ligarMenu() {
  const links = new Map([...document.querySelectorAll('.menu a')].map((a) => [a.hash.slice(1), a]));
  const secoes = [...document.querySelectorAll('section')].filter((s) => links.has(s.id));
  let clicada = ''; // seção pedida no menu, que fica marcada até a pessoa rolar por conta própria
  let ultimaRolagem = 0;
  let quadro = 0;

  const marcar = () => {
    quadro = 0;
    // A linha de leitura fica a 30% da tela e desce até o rodapé conforme a página acaba,
    // para a última seção também ser marcada.
    const falta = document.documentElement.scrollHeight - innerHeight - scrollY;
    const descida = Math.max(0, 1 - falta / (innerHeight * 0.5));
    const linha = innerHeight * (0.3 + 0.7 * descida);
    const lida = secoes.filter((s) => s.getBoundingClientRect().top + 60 <= linha).at(-1);
    const atual = clicada || lida?.id;
    links.forEach((link, id) => {
      if (id === atual) link.setAttribute('aria-current', 'true');
      else link.removeAttribute('aria-current');
    });
  };
  const agendar = () => {
    quadro ||= requestAnimationFrame(marcar);
  };

  links.forEach((link, id) => {
    link.addEventListener('click', () => {
      clicada = id;
      ultimaRolagem = Date.now();
      agendar();
    });
  });
  for (const tipo of ['wheel', 'touchmove', 'keydown', 'pointerdown']) {
    addEventListener(tipo, (evento) => {
      if (!evento.target.closest?.('.menu')) clicada = '';
    }, { passive: true });
  }
  addEventListener('scroll', () => {
    // rolagem depois de uma pausa já não é a do clique no menu
    if (Date.now() - ultimaRolagem > 250) clicada = '';
    ultimaRolagem = Date.now();
    agendar();
  }, { passive: true });
  addEventListener('resize', agendar);
  marcar();
}

function ligarFluxo(caixa) {
  const FORA_DA_TELA = -90;
  const CONSTRUIR = ['constr', 'audit', 'valid', 'ok2'];
  const FECHAR = ['fech', 'aprend', 'pub'];
  const CAMINHOS = {
    completo: ['pedido', 'triagem', 'analise', 'ok1', ...CONSTRUIR, ...FECHAR],
    volta: ['analise', 'ok1', 'analise', 'ok1', ...CONSTRUIR, ...CONSTRUIR, ...FECHAR],
    direto: ['pedido', 'fech', 'pub'],
  };
  // peças que acompanham um passo sem estar na sequência
  const COMPANHIA = {
    aprend: ['valor', 'fech-valor', 'valor-pub', 'aprend-analise'],
    constr: ['pbi', 'app', 'pbi-constr', 'app-constr'],
  };

  const barra = caixa.querySelector('.f-barra');
  const pausa = caixa.querySelector('.f-pausa');
  const todos = (seletor) => caixa.querySelectorAll(seletor);
  let parado = movimentoReduzido.matches;
  let estatico = parado; // sem animação, o caminho escolhido aparece todo aceso
  let visivel = false;
  let modo = 'completo';
  let passo = 0;
  let tempo = 0;
  let antes = 0;

  const apagar = () => todos('.on').forEach((e) => e.classList.remove('on'));

  const escolher = (novo) => {
    modo = novo;
    passo = 0;
    tempo = 0;
    apagar();
    const caminho = CAMINHOS[modo];
    const usadas = new Set(['log', ...caminho, ...caminho.slice(1).map((n, i) => `${caminho[i]}-${n}`)]);
    Object.entries(COMPANHIA).forEach(([n, extras]) => usadas.has(n) && extras.forEach((e) => usadas.add(e)));
    const parcial = modo !== 'completo';
    todos('[data-n], [data-l]').forEach((e) => {
      const usada = usadas.has(e.dataset.n || e.dataset.l);
      e.classList.toggle('fora', parcial && !usada);
      if (estatico && parcial && usada && e.dataset.l) e.classList.add('on');
    });
    todos('[data-m]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.m === modo));
    todos('.ficha').forEach((f) => f.setAttribute('cx', FORA_DA_TELA));
  };

  const chegar = (desenho, nome) => {
    apagar();
    const acesos = nome === 'aprend' ? ['aprend', 'valor'] : [nome];
    acesos.forEach((n) => desenho.querySelectorAll(`[data-n="${n}"]`).forEach((e) => e.classList.add('on')));
    desenho.querySelector('.ficha').setAttribute('cx', FORA_DA_TELA);
    const tracos = desenho.querySelectorAll('.tq');
    const cheios = Math.round(((passo + 1) / CAMINHOS[modo].length) * tracos.length);
    tracos.forEach((t, i) => t.classList.toggle('on', i < cheios));
  };

  const animar = (agora) => {
    requestAnimationFrame(animar);
    const passou = Math.min(agora - antes, 60);
    antes = agora;
    if (parado || !visivel) return;

    const desenho = [...todos('.fluxo')].find((s) => s.clientWidth);
    const nome = CAMINHOS[modo][passo];
    const proximo = CAMINHOS[modo][passo + 1];
    const linha = proximo && desenho.querySelector(`[data-l="${nome}-${proximo}"]`);
    if (tempo === 0) chegar(desenho, nome);
    tempo += passou;

    if (!linha) {
      if (tempo > 2200) {
        passo = 0;
        tempo = 0;
      }
      return;
    }
    const espera = nome.startsWith('ok') ? 1100 : 700;
    if (tempo <= espera) return;
    linha.classList.add('on');
    const tamanho = linha.getTotalLength();
    const duracao = Math.max(350, Math.min(1100, tamanho * 2.6));
    const andado = Math.min(1, (tempo - espera) / duracao);
    const ponto = linha.getPointAtLength(tamanho * andado);
    const ficha = desenho.querySelector('.ficha');
    ficha.setAttribute('cx', ponto.x);
    ficha.setAttribute('cy', ponto.y);
    if (andado === 1) {
      passo += 1;
      tempo = 0;
    }
  };

  const nomearPausa = () => {
    pausa.textContent = parado ? 'Animar' : 'Pausar';
    caixa.classList.toggle('parado', parado);
  };
  todos('[data-m]').forEach((b) => b.addEventListener('click', () => escolher(b.dataset.m)));
  pausa.addEventListener('click', () => {
    parado = !parado;
    if (!parado && estatico) {
      estatico = false;
      escolher(modo);
    }
    nomearPausa();
  });
  new IntersectionObserver(([e]) => { visivel = e.isIntersecting; }, { threshold: 0.15 }).observe(caixa);

  barra.hidden = false;
  escolher(modo);
  nomearPausa();
  requestAnimationFrame(animar);
}

ligarTema();
document.querySelectorAll('.carrossel').forEach(ligarCarrossel);
ligarMenu();
document.querySelectorAll('#fluxo').forEach(ligarFluxo);
