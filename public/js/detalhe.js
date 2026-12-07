import { getTendencia, modoExemplo, registrarAcao, registrarResultado } from './api.js';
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
  return `<article class="card exp">
    <header><h4>${esc(x.titulo)}</h4>
      <span class="chip">${esc(nomeEtapa(x.etapa))}</span>
      <span class="chip">${esc(FUNCIONALIDADES[x.funcionalidade] ?? x.funcionalidade)}</span>
      <span class="chip">${esc(LADOS[x.lado])}</span></header>
    <p class="hipotese">${esc(x.hipotese)}</p>
    <p><strong>O que muda:</strong> ${esc(x.mecanica)}</p>
    <p><strong>Piloto:</strong> ${esc(x.piloto)} · ${x.duracao_semanas} semanas · esforço ${esc(NIVEL[x.esforco])}</p>
    <ul class="metricas">${metrica(x.metrica_principal, 'Métrica principal')}${x.metricas_guarda.map((m) => metrica(m, 'Não pode piorar')).join('')}</ul>
    <button type="button" class="btn btn-testar" data-exp="${i}">Testar este experimento</button>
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
    return `<li><span class="dec d-${a.decisao}">${DECISOES[a.decisao]}</span> ${exp ? `· ${esc(exp)}` : ''}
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

function render(t) {
  const j = t.jogadas;
  document.title = `${t.nome} — Radar Comer Fora`;
  raiz.innerHTML = `
    <section class="cabeca">
      <h1>${esc(t.nome)}</h1>
      <p class="desc">${esc(t.descricao)}</p>
      <p class="chips">
        <span class="chip">Tamanho ${t.tamanho ?? '—'}</span>
        <span class="chip">Aceleração ${sinal(t.aceleracao)}%</span>
        <span class="chip">Confiança ${esc(NIVEL[j.confianca])}</span>
      </p>
      <p class="frase">${esc(j.frase_produto)}</p>
    </section>

    <section><h2>Onde toca a jornada do Comer Fora</h2>${jornada(j.etapas)}</section>

    <section class="dois">
      <article class="card"><h3>Para o usuário</h3>
        <p><strong>Quem:</strong> ${esc(j.usuario.quem)}</p>
        <p>${esc(j.usuario.dor_ou_desejo)} ${refs(j.usuario.evidencias)}</p></article>
      <article class="card"><h3>Para o restaurante</h3>
        <p><strong>Quem:</strong> ${esc(j.restaurante.perfil)}</p>
        <p>${esc(j.restaurante.oportunidade)} ${refs(j.restaurante.evidencias)}</p>
        <p class="barreira"><strong>Barreira:</strong> ${esc(j.restaurante.barreira)}</p></article>
    </section>

    <section><h2>Experimentos sugeridos</h2><div class="exps">${j.experimentos.map(experimento).join('')}</div></section>

    <section class="dois">
      <div><h2>Decisão</h2>${formDecisao(j.experimentos)}</div>
      <div><h2>Histórico</h2><div id="historico">${historico(t.acoes, j.experimentos)}</div></div>
    </section>

    <section><h2>Por que pode não valer</h2>
      <ul class="riscos">${j.riscos_de_leitura.map((r) => `<li>${esc(r)}</li>`).join('')}</ul>
      <p class="def">Confiança ${esc(NIVEL[j.confianca])}: ${esc(j.justificativa_confianca)}</p></section>

    <section><h2>Evidências</h2>
      <ol class="evidencias">${t.evidencias.map((e) => `<li id="${esc(e.id)}"><strong>${esc(e.id)}</strong>
        <a href="${esc(e.url)}" target="_blank" rel="noopener">${esc(e.titulo)}</a>
        <small>${esc(FONTES[e.fonte] ?? e.fonte)} · ${esc(e.data)}</small></li>`).join('')}</ol></section>
  `;
  ligarEventos(t);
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
