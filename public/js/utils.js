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

// Falha de rede (HTML aberto direto do disco) ou 404 em /api (Live Server ou
// outro servidor estático) = a API não está atrás desta página.
export function erroNaTela(el, e) {
  const semApi = e instanceof TypeError || /^404 em \//.test(e.message) || location.protocol === 'file:';
  const como = semApi
    ? `A API não respondeu nesta página. Abra pelo servidor do projeto:
       <code>uvicorn radar.api.app:app --reload</code> e acesse <code>http://localhost:8000</code>
       (abrir o HTML direto ou pelo Live Server não tem API).`
    : `Erro: ${esc(e.message)}.`;
  el.innerHTML = `<div class="erro"><p><strong>Não foi possível carregar os dados.</strong> ${como}</p>
    <p>Para ver com dados de exemplo: <a href="?mock=1">?mock=1</a>.</p></div>`;
}
