import { getHealth, getPainel, getTendencias, modoExemplo } from './api.js';
import { iconeDe, etapaPrincipal } from './icones.js';
import { DECISOES, ETAPAS, nomeEtapa } from './rotulos.js';
import { erroNaTela, esc, sinal } from './utils.js';

const $ = (id) => document.getElementById(id);
const link = (id) => `detalhe.html?id=${encodeURIComponent(id)}`;

// Preço (IPCA) e volume (PMS) lado a lado: "ficou mais caro" e "as pessoas
// estão comendo fora mais ou menos" são as duas primeiras perguntas do PM.
// No hero, como cartões brancos (o lugar do selo na página de detalhe).
function renderContexto(contexto) {
  const ipca = contexto?.ipca_fora_do_domicilio?.indicadores?.alimentacao_fora_do_domicilio;
  const pms = contexto?.pms_alimentacao;
  const blocos = [];
  if (ipca?.acumulado_12m != null) {
    blocos.push(`<div class="ctx-item"><p class="ctx-rot">Preço</p><p class="ctx-num">${sinal(ipca.acumulado_12m, 1)}%</p>
    <p class="ctx-txt">de comer fora em 12 meses</p><p class="ctx-fonte">IPCA · IBGE</p></div>`);
  }
  if (pms?.acumulado_12m != null) {
    const [ano, mes] = (pms.mes_referencia || '').split('-');
    blocos.push(`<div class="ctx-item"><p class="ctx-rot">Volume</p><p class="ctx-num">${sinal(pms.acumulado_12m, 1)}%</p>
    <p class="ctx-txt">de bares e restaurantes em 12 meses${ano ? ` até ${mes}/${ano}` : ''}</p><p class="ctx-fonte">Pesquisa Mensal de Serviços · IBGE</p></div>`);
  }
  return blocos.join('');
}

// Cartões com pílula vermelha em cima, como os cartões por fonte do detalhe.
function renderPainel(p) {
  const c = p.contagem;
  const taxa = p.taxa_conversao == null ? '—' : `${Math.round(p.taxa_conversao * 100)}%`;
  const cartao = (classe, rotulo, valor, legenda) => `<article class="kpi kpi-${classe}">
    <h3 class="fonte-cab">${rotulo}</h3>
    <div class="fonte-corpo"><p class="kpi-num">${valor}</p><p class="kpi-leg">${legenda}</p></div></article>`;
  const plural = (n, um, varios) => (n === 1 ? um : varios);
  const cards = [
    cartao('testar', 'Testar', c.testar, plural(c.testar, 'tendência em experimento', 'tendências em experimento')),
    cartao('acompanhar', 'Acompanhar', c.acompanhar, plural(c.acompanhar, 'tendência no radar', 'tendências no radar')),
    cartao('descartar', 'Descartar', c.descartar, plural(c.descartar, 'tendência descartada', 'tendências descartadas')),
    cartao('sem', 'Sem decisão', c.sem_decisao, 'esperando o time'),
    cartao('taxa', 'Conversão', taxa, 'das tendências viraram experimento'),
  ].join('');
  const testes = p.em_teste.length
    ? `<ul class="em-teste">${p.em_teste.map((t) => {
        const r = t.resultados.at(-1);
        const res = r ? `${esc(r.metrica)}: ${r.valor_antes ?? '?'} → ${r.valor_depois ?? '?'}` : 'em andamento';
        return `<li><span class="dec d-testar">Em teste</span> <a href="${link(t.tendencia_id)}">${esc(t.tendencia)}</a>
          <span class="em-teste-exp">· ${esc(t.experimento ?? 'experimento')}</span> <span class="em-teste-res">${res}</span></li>`;
      }).join('')}</ul>`
    : '<p class="vazio em-teste-vazio">Nenhum experimento em teste ainda. Abra uma tendência e escolha um experimento para testar.</p>';
  return `<div class="contagens">${cards}</div>${testes}`;
}

// --- filtro por etapa da jornada ------------------------------------------------
// Multisseleção: a tendência entra se toca QUALQUER etapa marcada. Nada marcado = todas.

// `?etapa=reserva,consumo` abre o radar já filtrado (link para mandar ao time).
const filtroEtapas = new Set((new URLSearchParams(location.search).get('etapa') || '').split(',').filter(Boolean));
const passaNoFiltro = (t) => !filtroEtapas.size || t.etapas.some((e) => filtroEtapas.has(e.etapa));

function renderFiltro(lista) {
  const chips = ETAPAS.map((e) => {
    const n = lista.filter((t) => t.etapas.some((x) => x.etapa === e.id)).length;
    const ativo = filtroEtapas.has(e.id);
    return `<button type="button" class="filtro-chip${ativo ? ' ativo' : ''}" data-etapa="${e.id}" aria-pressed="${ativo}"${n ? '' : ' disabled'}>
      <span class="ponto e-${e.id}"></span>${esc(e.nome)}<span class="filtro-n">${n}</span></button>`;
  }).join('');
  const limpar = filtroEtapas.size ? '<button type="button" class="filtro-limpar" data-limpar>Limpar</button>' : '';
  return `<p class="filtro-titulo">Etapa da jornada</p><div class="filtro-chips">${chips}${limpar}</div>`;
}

// --- matriz -----------------------------------------------------------------------
// SVG puro: x = Aceleração (−100..100), y = Tamanho (0..100).
// Área da bolha proporcional ao Tamanho (raio ∝ √Tamanho): com raio linear, uma
// tendência com o dobro do Tamanho pareceria ter o quádruplo.

const R_MIN = 11, R_MAX = 28;   // mínimo 11: abaixo disso o ícone não se lê
const raio = (tam) => R_MIN + (R_MAX - R_MIN) * Math.sqrt(Math.max(0, tam) / 100);
// "Comer na rua — calçada, food truck…" → "Comer na rua": o nome completo fica no título.
const nomeCurto = (nome) => nome.split(' — ')[0];

// Rótulo de cada bolha: tenta à direita, à esquerda, acima e abaixo, e fica na
// primeira posição que não bate em outro rótulo, em nenhuma bolha nem sai do
// gráfico. Se nenhuma serve, fica a que menos colide.
const ALTURA_ROTULO = 14;
const larguraRotulo = (texto) => texto.length * 6.6;

function caixaRotulo(b, lado, largura) {
  const gap = 6;
  if (lado === 'direita') return { x0: b.cx + b.r + gap, x1: b.cx + b.r + gap + largura, y0: b.cy - 9, y1: b.cy + 5, anchor: 'start', tx: b.cx + b.r + gap, ty: b.cy + 4 };
  if (lado === 'esquerda') return { x0: b.cx - b.r - gap - largura, x1: b.cx - b.r - gap, y0: b.cy - 9, y1: b.cy + 5, anchor: 'end', tx: b.cx - b.r - gap, ty: b.cy + 4 };
  if (lado === 'acima') return { x0: b.cx - largura / 2, x1: b.cx + largura / 2, y0: b.cy - b.r - gap - ALTURA_ROTULO, y1: b.cy - b.r - gap, anchor: 'middle', tx: b.cx, ty: b.cy - b.r - gap - 3 };
  return { x0: b.cx - largura / 2, x1: b.cx + largura / 2, y0: b.cy + b.r + gap, y1: b.cy + b.r + gap + ALTURA_ROTULO, anchor: 'middle', tx: b.cx, ty: b.cy + b.r + gap + 11 };
}

const caixasBatem = (a, b) => a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1;
function caixaBateCirculo(c, b) {
  const px = Math.max(c.x0, Math.min(b.cx, c.x1)), py = Math.max(c.y0, Math.min(b.cy, c.y1));
  return (px - b.cx) ** 2 + (py - b.cy) ** 2 < (b.r + 2) ** 2;
}

function posicionarRotulos(bolhas, limites) {
  const colocadas = [];
  // Bolhas maiores escolhem primeiro: o rótulo delas é o mais difícil de encaixar.
  [...bolhas].sort((a, b) => b.r - a.r).forEach((b) => {
    const largura = larguraRotulo(b.rotulo);
    let melhor = null, menorCusto = Infinity;
    for (const lado of ['direita', 'esquerda', 'acima', 'abaixo']) {
      const c = caixaRotulo(b, lado, largura);
      const fora = c.x0 < limites.x0 || c.x1 > limites.x1 || c.y0 < limites.y0 || c.y1 > limites.y1;
      const custo = (fora ? 100 : 0)
        + colocadas.filter((o) => caixasBatem(c, o)).length * 10
        + bolhas.filter((o) => o !== b && caixaBateCirculo(c, o)).length * 10;
      if (custo < menorCusto) { melhor = c; menorCusto = custo; }
      if (custo === 0) break;
    }
    b.rot = melhor;
    colocadas.push(melhor);
  });
}

function renderMatriz(lista) {
  const W = 760, H = 420, M = { l: 56, r: 24, t: 24, b: 48 };
  const x = (v) => M.l + ((v + 100) / 200) * (W - M.l - M.r);
  const y = (v) => H - M.b - (v / 100) * (H - M.t - M.b);
  const pontos = lista.filter((t) => t.tamanho != null && t.aceleracao != null);
  const semDado = lista.length - pontos.length;

  const grade = [0, 25, 50, 75, 100].map((v) => `
    <line class="${v === 0 ? 'eixo' : 'grade'}" x1="${M.l}" x2="${W - M.r}" y1="${y(v)}" y2="${y(v)}"/>
    <text class="rot" x="${M.l - 8}" y="${y(v) + 4}" text-anchor="end">${v}</text>`).join('');
  const marcasX = [-100, -50, 0, 50, 100].map((v) => `
    <line class="${v === 0 ? 'eixo' : 'grade'}" x1="${x(v)}" x2="${x(v)}" y1="${M.t}" y2="${H - M.b}"/>
    <text class="rot" x="${x(v)}" y="${H - M.b + 18}" text-anchor="middle">${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(v)}</text>`).join('');

  // Bolhas maiores atrás, para a pequena não sumir embaixo da grande.
  const itens = pontos.map((t) => {
    const dec = t.decisao_atual?.decisao;
    // A cor da bolha agora é a etapa; a decisão vai como etiqueta depois do nome.
    const rotulo = nomeCurto(t.nome) + (dec ? ` · ${DECISOES[dec]}` : '');
    return { t, dec, cx: x(t.aceleracao), cy: y(t.tamanho), r: raio(t.tamanho), rotulo };
  })
    .sort((a, b) => b.r - a.r);
  posicionarRotulos(itens, { x0: M.l, x1: W - M.r, y0: M.t - 16, y1: H - M.b });

  const bolhas = itens.map((it) => {
    const etapa = etapaPrincipal(it.t);
    const fora = !passaNoFiltro(it.t);
    const dica = `${it.t.nome}\nTamanho ${sinal(it.t.tamanho, 1).replace('+', '')} · Aceleração ${sinal(it.t.aceleracao, 1)}%`;
    const lado = it.r * 1.15;   // ícone proporcional à bolha
    const nome = esc(nomeCurto(it.t.nome));
    const etiqueta = it.dec ? `<tspan class="rot-dec rd-${it.dec}"> · ${DECISOES[it.dec]}</tspan>` : '';
    return `<a href="${link(it.t.id)}" class="${fora ? 'apagada' : ''}"><g class="bolha ic-${etapa}">
      <title>${esc(dica)}</title>
      <circle class="bolha-fundo" cx="${it.cx}" cy="${it.cy}" r="${it.r}"/>
      <svg class="bolha-icone" x="${it.cx - lado / 2}" y="${it.cy - lado / 2}" width="${lado}" height="${lado}" viewBox="0 0 24 24">${iconeDe(it.t)}</svg>
      <text x="${it.rot.tx}" y="${it.rot.ty}" text-anchor="${it.rot.anchor}">${nome}${etiqueta}</text></g></a>`;
  }).join('');

  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Matriz de tendências: Tamanho por Aceleração">
    ${grade}${marcasX}
    <text class="rot rot-eixo" x="${W - M.r}" y="${H - 8}" text-anchor="end">Aceleração → (%, últimos 3 meses × 3 anteriores)</text>
    <text class="rot rot-eixo" x="16" y="${(M.t + H - M.b) / 2}" text-anchor="middle" transform="rotate(-90 16 ${(M.t + H - M.b) / 2})">Tamanho - 0 a 100 →</text>
    ${bolhas}
  </svg>
  <p class="legenda">Cor e ícone = etapa principal da jornada:
    ${ETAPAS.map((e) => `<span class="l e-${e.id}"></span>${esc(e.nome)}`).join(' ')}
    · área da bolha ∝ Tamanho${semDado ? ` · ${semDado} tendência(s) ainda sem série suficiente` : ''}</p>`;
}

// --- lista de tendências (cartões em linha) ---------------------------------------
const decimal = (n) => (n == null ? '—' : Number(n).toFixed(1).replace('.', ','));

function cartaoTendencia(t) {
  const etapa = etapaPrincipal(t);
  const acel = t.aceleracao;
  const classeAcel = acel == null ? '' : acel >= 0 ? 'sobe' : 'cai';
  const dec = t.decisao_atual?.decisao;
  return `<article class="tc">
    <div class="tc-sinal">
      <span class="tc-icone ic-${etapa}" title="Etapa principal: ${esc(nomeEtapa(etapa))}">
        <svg viewBox="0 0 24 24" aria-hidden="true">${iconeDe(t)}</svg></span>
      <div>
        <a class="tc-nome" href="${link(t.id)}" title="${esc(t.nome)}">${esc(nomeCurto(t.nome))}</a>
        <p class="tc-meta">Aceleração ${sinal(acel, 1)}% · Tamanho ${decimal(t.tamanho)}</p>
      </div>
    </div>
    <div class="tc-acel">
      <p class="tc-acel-num ${classeAcel}">${sinal(acel)}%</p>
      <p class="tc-legenda">últimos 3 meses<br>vs 3 anteriores</p>
    </div>
    <div class="tc-frase">
      <p>${esc(t.frase_produto ?? '')}</p>
      <div class="tc-etapas">${t.etapas.map((e) => `<span class="tc-etapa i-${e.intensidade}" title="Intensidade ${esc(NIVEL_TXT[e.intensidade] || e.intensidade)}">${esc(nomeEtapa(e.etapa))}</span>`).join('')}</div>
    </div>
    <div class="tc-dec">
      ${dec ? `<span class="dec d-${dec}">${DECISOES[dec]}</span>` : '<span class="tc-sem">Sem decisão</span>'}
      <a class="tc-abrir" href="${link(t.id)}">${dec ? 'Ver jogadas' : 'Decidir'} →</a>
    </div>
  </article>`;
}
const NIVEL_TXT = { alta: 'alta', media: 'média', baixa: 'baixa' };

function renderLista(lista) {
  const visiveis = lista.filter(passaNoFiltro);
  if (!visiveis.length) return '<p class="vazio">Nenhuma tendência toca as etapas selecionadas.</p>';
  const cabecalho = ['Tendência', 'Aceleração', 'O que significa para o Comer Fora', 'Decisão']
    .map((c, i) => `<span><b>${i + 1}</b>${c}</span>`).join('');
  const cartoes = [...visiveis].sort((a, b) => (b.aceleracao ?? -999) - (a.aceleracao ?? -999)).map(cartaoTendencia).join('');
  return `<div class="tl"><div class="tl-cab" aria-hidden="true">${cabecalho}</div>${cartoes}</div>`;
}

function renderVazio(h) {
  if (!h.gerado_em) {
    return `<div class="erro"><p><strong>O radar ainda não foi publicado.</strong> Rode o pipeline
      (<code>python -u -m radar.pipeline tudo</code>, ou só <code>... publicar</code> se a coleta e a IA já rodaram)
      e recarregue a página.</p></div>`;
  }
  const itens = h.bloqueadas.map((b) => `<li><strong>${esc(b.id)}</strong>: ${esc((b.erros || []).join('; ') || 'sem motivo registrado')}</li>`).join('');
  return `<div class="erro"><p><strong>Nenhuma tendência publicada.</strong> A IA #2 bloqueou todas na última rodada:</p><ul>${itens}</ul></div>`;
}

function desenharTendencias(lista) {
  $('filtro').innerHTML = renderFiltro(lista);
  $('matriz').innerHTML = renderMatriz(lista);
  $('lista').innerHTML = renderLista(lista);
}

async function iniciar() {
  $('rodape').innerHTML = modoExemplo()
    ? 'Modo exemplo: dados ilustrativos. <a href="?mock=0">Sair do modo exemplo</a>'
    : 'Fontes: MediaCloud, OpenAlex, RSS de veículos brasileiros, Wikipédia, IBGE (IPCA e PMS). Nenhum dado interno do iFood.';
  try {
    const [painel, lista, health] = await Promise.all([getPainel(), getTendencias(), getHealth()]);
    $('contexto').innerHTML = renderContexto(painel.contexto);
    $('hero-meta').textContent = [
      health.gerado_em && `Atualizado em ${new Date(health.gerado_em).toLocaleDateString('pt-BR')}`,
      `${lista.length} ${lista.length === 1 ? 'tendência publicada' : 'tendências publicadas'}`,
      'Dados públicos, sem dado interno do iFood',
    ].filter(Boolean).join(' · ');
    const n = $('n-tendencias');
    n.textContent = lista.length; n.hidden = !lista.length;
    if (!lista.length) {
      $('lista').innerHTML = renderVazio(health);
      return;
    }
    $('painel').innerHTML = renderPainel(painel);
    desenharTendencias(lista);
    $('filtro').addEventListener('click', (ev) => {
      const botao = ev.target.closest('button');
      if (!botao) return;
      if (botao.hasAttribute('data-limpar')) filtroEtapas.clear();
      else if (filtroEtapas.has(botao.dataset.etapa)) filtroEtapas.delete(botao.dataset.etapa);
      else filtroEtapas.add(botao.dataset.etapa);
      desenharTendencias(lista);
    });
  } catch (e) {
    erroNaTela($('lista'), e);
  }
}

iniciar();
