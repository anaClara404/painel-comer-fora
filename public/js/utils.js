export function esc(texto) {
  return String(texto ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
}

export function sinal(n, casas = 0) {
  if (n === null || n === undefined) return '—';
  const v = Number(n).toFixed(casas).replace('.', ',');
  return n > 0 ? `+${v}` : v;
}

export function data(iso) {
  if (!iso) return '';
  return new Date(iso).toLocaleDateString('pt-BR', { day: '2-digit', month: 'short', year: 'numeric' });
}

export function erroNaTela(el, e) {
  el.innerHTML = `<p class="erro">Não foi possível carregar os dados (${esc(e.message)}).
    Para ver com dados de exemplo, abra com <a href="?mock=1">?mock=1</a>.</p>`;
}
