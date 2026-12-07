import { excluirAcao, getTendencia, modoExemplo, registrarAcao, registrarResultado } from './api.js';
import { etapaPrincipal, iconeDe } from './icones.js';
import { DECISOES, ETAPAS, FONTES, FUNCIONALIDADES, LADOS, NIVEL, nomeEtapa } from './rotulos.js';
import { data, erroNaTela, esc, sinal } from './utils.js';

const id = new URLSearchParams(location.search).get('id');
const raiz = document.getElementById('conteudo');

// "E2" vira link para a evidência na mesma página.
const refs = (ids) => (ids || []).map((e) => `<a class="ref" href="#${esc(e)}">${esc(e)}</a>`).join(' ');

function jornada(etapas) {
  const por = Object.fromEntries(etapas.map((e) => [e.etapa, e]));
  return `<ol class="jornada">${ETAPAS.map((et) => {
    const e = por[et.id];
    return `<li class="${e ? `ativa i-${e.intensidade}` : ''}"><span>${et.nome}</span>${e ? `<small>${NIVEL[e.intensidade]}</small>` : ''}</li>`;
  }).join('')}</ol>
  <ul class="porques">${etapas.map((e) => `<li><strong>${nomeEtapa(e.etapa)}:</strong> ${esc(e.porque)} ${refs(e.evidencias)}</li>`).join('')}</ul>`;
}

function metrica(m, rotulo) {
  return `<li><strong>${rotulo}:</strong> ${esc(m.nome)} (${m.direcao === 'aumentar' ? '↑' : '↓'}) — <span class="def">${esc(m.definicao)}</span></li>`;
}

function experimento(x, i) {
  return `<article class="exp">
    <h4 class="exp-titulo">${esc(x.titulo)}</h4>
    <div class="exp-corpo">
    <p class="exp-chips"><span class="chip">${esc(nomeEtapa(x.etapa))}</span>
      <span class="chip">${esc(FUNCIONALIDADES[x.funcionalidade] ?? x.funcionalidade)}</span>
      <span class="chip">${esc(LADOS[x.lado])}</span></p>
    <p class="hipotese">${esc(x.hipotese)}</p>
    <p><strong>O que muda:</strong> ${esc(x.mecanica)}</p>
    <p><strong>Piloto:</strong> ${esc(x.piloto)} · ${x.duracao_semanas} semanas · esforço ${esc(NIVEL[x.esforco])}</p>
    <ul class="metricas">${metrica(x.metrica_principal, 'Métrica principal')}${x.metricas_guarda.map((m) => metrica(m, 'Não pode piorar')).join('')}</ul>
    <button type="button" class="btn btn-testar" data-exp="${i}">Testar este experimento</button>
    </div>
  </article>`;
}

function historico(acoes, exps) {
  if (!acoes.length) return '<p class="vazio">Nenhuma decisão registrada ainda.</p>';
  return `<ul class="historico">${acoes.map((a) => {
    const exp = a.decisao === 'testar' && a.experimento != null ? exps[a.experimento]?.titulo : null;
    const res = (a.resultados || []).map((r) => `<li>${esc(r.metrica)}: ${r.valor_antes ?? '?'} → ${r.valor_depois ?? '?'} ${r.observacao ? `— ${esc(r.observacao)}` : ''}</li>`).join('');
    const formRes = a.decisao === 'testar' && !modoExemplo() ? `
      <details><summary>Registrar resultado</summary>
        <form class="form-resultado" data-acao="${a.id}">
          <input name="metrica" required maxlength="120" placeholder="Métrica" value="${esc(exps[a.experimento]?.metrica_principal?.nome ?? '')}">
          <input name="valor_antes" type="number" step="any" placeholder="Antes">
          <input name="valor_depois" type="number" step="any" placeholder="Depois">
          <input name="observacao" maxlength="1000" placeholder="Observação">
          <button class="btn">Salvar</button>
        </form></details>` : '';
    return `<li><button type="button" class="btn-excluir" data-excluir="${a.id}" title="Excluir esta decisão"
        aria-label="Excluir decisão ${esc(DECISOES[a.decisao])} de ${data(a.criado_em)}">Excluir</button>
      <span class="dec d-${a.decisao}">${DECISOES[a.decisao]}</span> ${exp ? `· ${esc(exp)}` : ''}
      <small>${data(a.criado_em)}${a.responsavel ? ` · ${esc(a.responsavel)}` : ''}</small>
      ${a.comentario ? `<p>${esc(a.comentario)}</p>` : ''}${res ? `<ul>${res}</ul>` : ''}${formRes}</li>`;
  }).join('')}</ul>`;
}

function formDecisao(exps) {
  return `<form id="form-decisao" class="card form-decisao">
    <fieldset><legend>O que o time vai fazer com esta tendência?</legend>
      ${Object.entries(DECISOES).map(([k, v], i) => `<label><input type="radio" name="decisao" value="${k}" ${i === 0 ? 'checked' : ''}> ${v}</label>`).join('')}
    </fieldset>
    <label>Experimento <select name="experimento">${exps.map((x, i) => `<option value="${i}">${esc(x.titulo)}</option>`).join('')}</select></label>
    <label>Responsável <input name="responsavel" maxlength="120" placeholder="ex.: time de Reservas"></label>
    <label>Comentário <textarea name="comentario" maxlength="1000" rows="3" placeholder="Por que esta decisão?"></textarea></label>
    <button class="btn btn-primario">Registrar decisão</button>
    <p class="aviso" id="aviso-decisao"></p>
  </form>`;
}

// --- sinais por fonte: um mini-gráfico por fonte -----------------------------------
// As fontes medem coisas diferentes (share de matérias, artigos, visitas), então
// cada uma tem o próprio eixo: small multiples, nunca um gráfico de dois eixos.
// Mês sem dado (None) é buraco na linha, não zero.

const UNIDADE = {
  mediacloud: { fator: 1e6, texto: 'matérias por milhão publicadas' },
  openalex: { fator: 1, texto: 'artigos científicos por mês' },
  rss: { fator: 1, texto: 'matérias por mês nos feeds' },
  wikipedia: { fator: 1, texto: 'visitas por mês aos verbetes' },
};
const MESES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];
const nomeMes = (m) => `${MESES[Number(m.slice(5, 7)) - 1]}/${m.slice(2, 4)}`;
const numero = (v) => (v == null ? '—' : v.toLocaleString('pt-BR', { maximumFractionDigits: v < 10 ? 1 : 0 }));

function nivel(valores) {   // média dos 3 últimos meses com dado — a mesma régua do Tamanho
  const v = valores.filter((x) => x != null).slice(-3);
  return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null;
}

// Geometria única: o desenho e o tooltip usam as mesmas escalas.
const G = { W: 280, H: 112, l: 4, r: 4, t: 10, b: 18 };
function escalas(n, valores) {
  const max = Math.max(...valores.filter((v) => v != null), 0) || 1;   // eixo começa em zero
  return {
    x: (i) => G.l + (i / Math.max(1, n - 1)) * (G.W - G.l - G.r),
    y: (v) => G.H - G.b - (v / max) * (G.H - G.t - G.b),
  };
}

function miniGrafico(fonte, meses, valores) {
  const { W, H } = G, M = { l: G.l, r: G.r, t: G.t, b: G.b };
  const { x, y } = escalas(meses.length, valores);
  // Uma sub-linha por trecho contínuo: mês sem dado quebra a linha.
  let d = '', aberto = false;
  valores.forEach((v, i) => {
    if (v == null) { aberto = false; return; }
    d += `${aberto ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`;
    aberto = true;
  });
  const ult = valores.map((v, i) => [v, i]).filter(([v]) => v != null).at(-1);
  const alvos = meses.map((m, i) => {
    const w = (W - M.l - M.r) / Math.max(1, meses.length - 1);
    return `<rect class="alvo" x="${x(i) - w / 2}" y="0" width="${w}" height="${H - M.b}" data-i="${i}"/>`;
  }).join('');
  return `<svg class="mini" viewBox="0 0 ${W} ${H}" data-fonte="${fonte}" role="img"
      aria-label="${esc(FONTES[fonte] ?? fonte)}: série mensal de ${nomeMes(meses[0])} a ${nomeMes(meses.at(-1))}">
    <line class="mini-base" x1="${M.l}" x2="${W - M.r}" y1="${H - M.b}" y2="${H - M.b}"/>
    <path class="mini-linha" d="${d}"/>
    ${ult ? `<circle class="mini-ult" cx="${x(ult[1])}" cy="${y(ult[0])}" r="4"/>` : ''}
    <line class="mini-cursor" x1="0" x2="0" y1="${M.t}" y2="${H - M.b}" visibility="hidden"/>
    <circle class="mini-ponto" r="4.5" visibility="hidden"/>
    <text class="mini-eixo" x="${M.l}" y="${H - 4}">${nomeMes(meses[0])}</text>
    <text class="mini-eixo" x="${W - M.r}" y="${H - 4}" text-anchor="end">${nomeMes(meses.at(-1))}</text>
    ${alvos}
  </svg>`;
}

function cartaoFonte(fonte, serie, dims) {
  const u = UNIDADE[fonte] || { fator: 1, texto: serie.unidade };
  const meses = Object.keys(serie.serie).sort();
  const valores = meses.map((m) => (serie.serie[m] == null ? null : serie.serie[m] * u.fator));
  const medidos = valores.filter((v) => v != null).length;
  const acel = dims?.aceleracao;
  const variacao = acel == null
    ? `<p class="fonte-var neutra">série curta: ${medidos} de ${meses.length} meses medidos</p>`
    : `<p class="fonte-var ${acel >= 0 ? 'sobe' : 'cai'}">${acel >= 0 ? '↑' : '↓'} ${sinal(acel)}% <small>3 meses vs 3 anteriores</small></p>`;
  const linhas = meses.map((m, i) => `<tr><td>${nomeMes(m)}</td><td>${numero(valores[i])}</td></tr>`).join('');
  return `<article class="fonte">
    <h3 class="fonte-cab">${esc(FONTES[fonte] ?? fonte)}</h3>
    <div class="fonte-corpo">
      <p class="fonte-num">${numero(nivel(valores))}</p>
      <p class="fonte-un">${esc(u.texto)} <small>(média dos 3 últimos meses)</small></p>
      ${variacao}
      ${medidos ? miniGrafico(fonte, meses, valores) : ''}
      <details class="fonte-tabela"><summary>Ver valores</summary><table><tbody>${linhas}</tbody></table></details>
    </div>
  </article>`;
}

// Tooltip + cursor vertical no mini-gráfico (um único balão para a página).
function ligarGraficos(t) {
  const balao = document.getElementById('balao');
  document.querySelectorAll('svg.mini').forEach((svg) => {
    const fonte = svg.dataset.fonte;
    const u = UNIDADE[fonte] || { fator: 1, texto: '' };
    const serie = t.series[fonte].serie;
    const meses = Object.keys(serie).sort();
    const cursor = svg.querySelector('.mini-cursor'), ponto = svg.querySelector('.mini-ponto');
    const { y } = escalas(meses.length, meses.map((m) => (serie[m] == null ? null : serie[m] * u.fator)));
    svg.addEventListener('mousemove', (ev) => {
      const alvo = ev.target.closest('.alvo');
      if (!alvo) return;
      const i = Number(alvo.dataset.i), bruto = serie[meses[i]];
      const r = alvo.getBBox(), cx = r.x + r.width / 2;
      cursor.setAttribute('x1', cx); cursor.setAttribute('x2', cx); cursor.setAttribute('visibility', 'visible');
      if (bruto == null) ponto.setAttribute('visibility', 'hidden');
      else {
        ponto.setAttribute('cx', cx); ponto.setAttribute('cy', y(bruto * u.fator));
        ponto.setAttribute('visibility', 'visible');
      }
      balao.innerHTML = `<strong>${nomeMes(meses[i])}</strong> ${bruto == null ? 'sem dado' : `${numero(bruto * u.fator)} <small>${esc(u.texto)}</small>`}`;
      balao.hidden = false;
      balao.style.left = `${ev.pageX + 12}px`;
      balao.style.top = `${ev.pageY - 36}px`;
    });
    svg.addEventListener('mouseleave', () => {
      cursor.setAttribute('visibility', 'hidden'); ponto.setAttribute('visibility', 'hidden'); balao.hidden = true;
    });
  });
}

// Seção recolhível com faixa de título (aberta por padrão).
const secao = (titulo, corpo, extra = '') => `<details class="secao" open>
  <summary class="secao-cab"><span>${titulo}</span>${extra}<span class="secao-seta" aria-hidden="true"></span></summary>
  <div class="secao-corpo">${corpo}</div></details>`;

function render(t) {
  const j = t.jogadas;
  document.title = `${t.nome} — Radar Comer Fora`;
  const etapa = etapaPrincipal(j);
  const fontes = Object.keys(FONTES).filter((f) => t.series?.[f]);
  const ultimoMes = fontes.flatMap((f) => Object.keys(t.series[f].serie)).sort().at(-1);
  raiz.innerHTML = `
    <section class="hero">
      <div class="hero-texto">
        <h1>${esc(t.nome)}</h1>
        <p class="hero-desc">${esc(t.descricao)}</p>
        <p class="hero-meta">${ultimoMes ? `Dados até ${nomeMes(ultimoMes)}` : ''} · Etapa principal: ${esc(nomeEtapa(etapa))}</p>
        <p class="hero-chips">
          <span>Tamanho <b>${t.tamanho == null ? '—' : String(t.tamanho).replace('.', ',')}</b></span>
          <span>Aceleração <b>${sinal(t.aceleracao)}%</b></span>
          <span>Confiança <b>${esc(NIVEL[j.confianca])}</b></span>
        </p>
      </div>
      <div class="hero-selo ic-${etapa}" aria-hidden="true"><svg viewBox="0 0 24 24">${iconeDe(j, t.id)}</svg></div>
    </section>

    <section aria-label="Sinais por fonte">
      <div class="fontes">${fontes.map((f) => cartaoFonte(f, t.series[f], t.por_fonte?.[f])).join('')}</div>
      <p class="def nota-fontes">Cada fonte tem a própria escala. Tamanho e Aceleração da tendência são a média das fontes com dado.</p>
    </section>

    ${secao('O que significa para o Comer Fora', `<p class="frase">${esc(j.frase_produto)}</p>${jornada(j.etapas)}`)}

    <div class="dois">
      ${secao('Para o usuário', `<p class="quem">${esc(j.usuario.quem)}</p><p>${esc(j.usuario.dor_ou_desejo)} ${refs(j.usuario.evidencias)}</p>`)}
      ${secao('Para o restaurante', `<p class="quem">${esc(j.restaurante.perfil)}</p>
        <p>${esc(j.restaurante.oportunidade)} ${refs(j.restaurante.evidencias)}</p>
        <p class="barreira"><strong>Barreira:</strong> ${esc(j.restaurante.barreira)}</p>`)}
    </div>

    ${secao('Experimentos sugeridos', `<div class="exps">${j.experimentos.map(experimento).join('')}</div>`)}

    ${secao('Decisão do time', `<div class="dois dois-justo">
      <div>${formDecisao(j.experimentos)}</div>
      <div><h3 class="sub-h">Histórico</h3><div id="historico">${historico(t.acoes, j.experimentos)}</div></div></div>`)}

    ${secao('Por que pode não valer', `<ul class="riscos">${j.riscos_de_leitura.map((r) => `<li>${esc(r)}</li>`).join('')}</ul>
      <p class="def">Confiança ${esc(NIVEL[j.confianca])}: ${esc(j.justificativa_confianca)}</p>`)}

    ${secao('Evidências', `<ol class="evidencias">${t.evidencias.map((e) => `<li id="${esc(e.id)}"><strong>${esc(e.id)}</strong>
        <a href="${esc(e.url)}" target="_blank" rel="noopener">${esc(e.titulo)}</a>
        <small>${esc(FONTES[e.fonte] ?? e.fonte)} · ${esc(e.data)}</small></li>`).join('')}</ol>`,
      `<span class="secao-n">${t.evidencias.length}</span>`)}
    <div id="balao" class="balao" hidden></div>
  `;
  ligarEventos(t);
  ligarGraficos(t);
}

function ligarEventos(t) {
  const form = document.getElementById('form-decisao');
  document.querySelectorAll('.btn-testar').forEach((b) => b.addEventListener('click', () => {
    form.decisao.value = 'testar';
    form.experimento.value = b.dataset.exp;
    form.scrollIntoView({ behavior: 'smooth' });
    form.comentario.focus();
  }));

  form.addEventListener('submit', async (ev) => {
    ev.preventDefault();
    const f = new FormData(form);
    const decisao = f.get('decisao');
    try {
      await registrarAcao(t.id, {
        decisao,
        experimento: decisao === 'testar' ? Number(f.get('experimento')) : null,
        comentario: f.get('comentario') || '',
        responsavel: f.get('responsavel') || '',
      });
      await carregar();
    } catch (e) {
      document.getElementById('aviso-decisao').textContent = `Não foi possível salvar: ${e.message}`;
    }
  });

  // Excluir é definitivo e leva os resultados junto: confirma antes, dizendo isso.
  document.querySelectorAll('[data-excluir]').forEach((b) => b.addEventListener('click', async () => {
    const acao = t.acoes.find((a) => String(a.id) === b.dataset.excluir);
    const nRes = acao?.resultados?.length || 0;
    const aviso = `Excluir a decisão "${DECISOES[acao?.decisao] ?? ''}" de ${data(acao?.criado_em)}?`
      + (nRes === 1 ? '\n\nO resultado registrado nela também será apagado.'
        : nRes > 1 ? `\n\nOs ${nRes} resultados registrados nela também serão apagados.` : '')
      + '\n\nNão dá para desfazer.';
    if (!confirm(aviso)) return;
    b.disabled = true;
    try {
      await excluirAcao(b.dataset.excluir);
      await carregar();
    } catch (e) {
      b.disabled = false;
      alert(`Não foi possível excluir: ${e.message}`);
    }
  }));

  document.querySelectorAll('.form-resultado').forEach((fr) => fr.addEventListener('submit', async (ev) => {
    ev.preventDefault();
    const f = new FormData(fr);
    const num = (k) => (f.get(k) === '' ? null : Number(f.get(k)));
    try {
      await registrarResultado(fr.dataset.acao, {
        metrica: f.get('metrica'), valor_antes: num('valor_antes'), valor_depois: num('valor_depois'), observacao: f.get('observacao') || '',
      });
      await carregar();
    } catch (e) {
      alert(`Não foi possível salvar: ${e.message}`);
    }
  }));
}

async function carregar() {
  if (!id) return erroNaTela(raiz, new Error('faltou ?id= na URL'));
  try {
    render(await getTendencia(id));
  } catch (e) {
    erroNaTela(raiz, e);
  }
}

carregar();
