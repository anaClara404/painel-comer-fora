import { getPainel, getTendencias, modoExemplo } from './api.js';
import { DECISOES, nomeEtapa } from './rotulos.js';
import { erroNaTela, esc, sinal } from './utils.js';

const $ = (id) => document.getElementById(id);
const link = (id) => `detalhe.html?id=${encodeURIComponent(id)}`;

// Preço (IPCA) e volume (PMS) lado a lado: "ficou mais caro" e "as pessoas
// estão comendo fora mais ou menos" são as duas primeiras perguntas do PM.
function renderContexto(contexto) {
  const ipca = contexto?.ipca_fora_do_domicilio?.indicadores?.alimentacao_fora_do_domicilio;
  const pms = contexto?.pms_alimentacao;
  const blocos = [];
  if (ipca?.acumulado_12m != null) {
    blocos.push(`<div><p class="contexto-num">${sinal(ipca.acumulado_12m, 1)}%</p>
    <p class="contexto-txt"><strong>preço</strong> de comer fora em 12 meses<br><small>IPCA · IBGE</small></p></div>`);
  }
  if (pms?.acumulado_12m != null) {
    const [ano, mes] = (pms.mes_referencia || '').split('-');
    const ate = ano ? ` até ${mes}/${ano}` : '';
    blocos.push(`<div><p class="contexto-num">${sinal(pms.acumulado_12m, 1)}%</p>
    <p class="contexto-txt"><strong>volume</strong> de bares e restaurantes em 12 meses${ate}<br><small>Pesquisa Mensal de Serviços · IBGE</small></p></div>`);
  }
  return blocos.join('');
}

function renderPainel(p) {
  const c = p.contagem;
  const taxa = p.taxa_conversao == null ? '—' : `${Math.round(p.taxa_conversao * 100)}%`;
  const cards = [
    ['testar', c.testar], ['acompanhar', c.acompanhar], ['descartar', c.descartar], ['sem_decisao', c.sem_decisao],
  ].map(([k, n]) => `<div class="cont cont-${k}"><span>${n}</span>${k === 'sem_decisao' ? 'Sem decisão' : DECISOES[k]}</div>`).join('');
  const testes = p.em_teste.length
    ? `<ul class="em-teste">${p.em_teste.map((t) => {
        const r = t.resultados.at(-1);
        const res = r ? ` → ${esc(r.metrica)}: ${r.valor_antes ?? '?'} → ${r.valor_depois ?? '?'}` : ' → em andamento';
        return `<li><a href="${link(t.tendencia_id)}">${esc(t.tendencia)}</a> · ${esc(t.experimento ?? 'experimento')}${esc(res)}</li>`;
      }).join('')}</ul>`
    : '<p class="vazio">Nenhum experimento em teste ainda.</p>';
  return `<div class="contagens">${cards}<div class="cont cont-taxa"><span>${taxa}</span>viraram experimento</div></div>${testes}`;
}

// Matriz em SVG puro: x = Aceleração (−100..100), y = Tamanho (0..100).
function renderMatriz(lista) {
  const W = 720, H = 380, M = { l: 48, r: 16, t: 16, b: 40 };
  const x = (v) => M.l + ((v + 100) / 200) * (W - M.l - M.r);
  const y = (v) => H - M.b - (v / 100) * (H - M.t - M.b);
  const pontos = lista.filter((t) => t.tamanho != null && t.aceleracao != null);
  const semDado = lista.length - pontos.length;
  const bolhas = pontos.map((t) => {
    const d = t.decisao_atual?.decisao || 'nenhuma';
    return `<a href="${link(t.id)}"><g class="bolha b-${d}">
      <circle cx="${x(t.aceleracao)}" cy="${y(t.tamanho)}" r="9"><title>${esc(t.nome)}</title></circle>
      <text x="${x(t.aceleracao) + 13}" y="${y(t.tamanho) + 4}">${esc(t.nome)}</text></g></a>`;
  }).join('');
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Matriz de tendências">
    <line class="eixo" x1="${x(0)}" x2="${x(0)}" y1="${M.t}" y2="${H - M.b}"/>
    <line class="eixo" x1="${M.l}" x2="${W - M.r}" y1="${H - M.b}" y2="${H - M.b}"/>
    <text class="rot" x="${W - M.r}" y="${H - 10}" text-anchor="end">Aceleração → (%, últimos 3 meses × 3 anteriores)</text>
    <text class="rot" x="${M.l - 36}" y="${M.t + 4}">Tamanho ↑</text>
    <text class="rot" x="${x(-100)}" y="${H - M.b + 16}">−100</text>
    <text class="rot" x="${x(0)}" y="${H - M.b + 16}" text-anchor="middle">0</text>
    <text class="rot" x="${x(100)}" y="${H - M.b + 16}" text-anchor="end">+100</text>
    ${bolhas}
  </svg>
  <p class="legenda"><span class="l l-testar"></span>Testar <span class="l l-acompanhar"></span>Acompanhar
    <span class="l l-descartar"></span>Descartar <span class="l l-nenhuma"></span>Sem decisão
    ${semDado ? ` · ${semDado} tendência(s) ainda sem série suficiente` : ''}</p>`;
}

function renderLista(lista) {
  const linhas = [...lista].sort((a, b) => (b.aceleracao ?? -999) - (a.aceleracao ?? -999)).map((t) => `
    <tr>
      <td><a href="${link(t.id)}">${esc(t.nome)}</a></td>
      <td>${esc(t.frase_produto ?? '')}</td>
      <td>${t.etapas.map((e) => `<span class="chip i-${e.intensidade}">${esc(nomeEtapa(e.etapa))}</span>`).join(' ')}</td>
      <td class="num">${sinal(t.aceleracao)}%</td>
      <td>${t.decisao_atual ? `<span class="dec d-${t.decisao_atual.decisao}">${DECISOES[t.decisao_atual.decisao]}</span>` : '<span class="vazio">—</span>'}</td>
    </tr>`).join('');
  return `<table class="tabela">
    <thead><tr><th>Tendência</th><th>O que significa para o Comer Fora</th><th>Etapas da jornada</th><th>Aceleração</th><th>Decisão</th></tr></thead>
    <tbody>${linhas}</tbody></table>`;
}

async function iniciar() {
  $('rodape').innerHTML = modoExemplo()
    ? 'Modo exemplo: dados ilustrativos. <a href="?mock=0">Sair do modo exemplo</a>'
    : 'Fontes: MediaCloud, OpenAlex, Querido Diário, RSS de veículos brasileiros, Wikipédia, IBGE (IPCA e PMS). Nenhum dado interno do iFood.';
  try {
    const [painel, lista] = await Promise.all([getPainel(), getTendencias()]);
    $('contexto').innerHTML = renderContexto(painel.contexto);
    $('painel').innerHTML = renderPainel(painel);
    $('matriz').innerHTML = renderMatriz(lista);
    $('lista').innerHTML = renderLista(lista);
  } catch (e) {
    erroNaTela($('lista'), e);
  }
}

iniciar();
