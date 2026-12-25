// Roda antes de a página aparecer, para ela já abrir no tema certo.
(() => {
  const sistema = matchMedia('(prefers-color-scheme: dark)');

  const escolhido = () => {
    try {
      const tema = localStorage.getItem('tema');
      return tema === 'claro' || tema === 'escuro' ? tema : '';
    } catch {
      return ''; // navegador sem armazenamento: vale o sistema
    }
  };
  const aplicar = () => {
    document.documentElement.dataset.tema = escolhido() || (sistema.matches ? 'escuro' : 'claro');
  };

  aplicar();
  sistema.addEventListener('change', aplicar);
})();
