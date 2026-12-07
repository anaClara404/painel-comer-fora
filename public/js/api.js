// Única porta de acesso a dado do front.
//
// Modo exemplo (`?mock=1`): lê fixtures/radar-exemplo.json e calcula lista,
// painel e detalhe aqui mesmo — o front roda sem back. Decisões no modo
// exemplo ficam só na sessão do navegador. `?mock=0` volta ao normal.

const API = '/api';
const CHAVE_MOCK = 'radar-mock';
const CHAVE_TOKEN = 'radar-token';

const params = new URLSearchParams(location.search);
if (params.has('mock')) sessionStorage.setItem(CHAVE_MOCK, params.get('mock'));
export const modoExemplo = () => sessionStorage.getItem(CHAVE_MOCK) === '1';

// --- rede ----------------------------------------------------------------------

async function get(caminho) {
  const r = await fetch(API + caminho, { headers: { Accept: 'application/json' } });
  if (!r.ok) throw new Error(`${r.status} em ${caminho}`);
  return r.json();
}

async function post(caminho, corpo, tentouToken = false) {
  const headers = { 'Content-Type': 'application/json' };
  const token = localStorage.getItem(CHAVE_TOKEN);
  if (token) headers['X-Radar-Token'] = token;
  const r = await fetch(API + caminho, { method: 'POST', headers, body: JSON.stringify(corpo) });
  if (r.status === 401 && !tentouToken) {
    const codigo = prompt('Código do time para registrar decisões:');
    if (!codigo) throw new Error('sem código do time');
    localStorage.setItem(CHAVE_TOKEN, codigo.trim());
    return post(caminho, corpo, true);
  }
  if (!r.ok) throw new Error(`${r.status} em ${caminho}: ${await r.text()}`);
  return r.json();
}

// --- modo exemplo --------------------------------------------------------------

let _exemplo;
async function exemplo() {
  _exemplo ??= await (await fetch('fixtures/radar-exemplo.json')).json();
  return _exemplo;
}
const acoesSessao = () => JSON.parse(sessionStorage.getItem('radar-acoes') || '[]');
const maisNova = (a, b) => b.criado_em.localeCompare(a.criado_em) || b.id - a.id;
const vigente = (acoes, id) => acoes.filter((a) => a.tendencia_id === id).sort(maisNova)[0];

function itemLista(t, acoes) {
  const j = t.jogadas || {};
  const v = vigente(acoes, t.id);
  return {
    id: t.id, nome: t.nome, tamanho: t.tamanho, aceleracao: t.aceleracao,
    frase_produto: j.frase_produto, confianca: j.confianca,
    etapas: (j.etapas || []).map((e) => ({ etapa: e.etapa, intensidade: e.intensidade })),
    decisao_atual: v ? { decisao: v.decisao, criado_em: v.criado_em } : null,
  };
}

// --- interface pública -----------------------------------------------------------

export async function getTendencias() {
  if (!modoExemplo()) return get('/tendencias');
  const r = await exemplo();
  const acoes = [...(r.acoes || []), ...acoesSessao()];
  return r.tendencias.filter((t) => t.status === 'publicado').map((t) => itemLista(t, acoes));
}

export async function getTendencia(id) {
  if (!modoExemplo()) return get(`/tendencias/${encodeURIComponent(id)}`);
  const r = await exemplo();
  const t = r.tendencias.find((x) => x.id === id && x.status === 'publicado');
  if (!t) throw new Error('404');
  const acoes = [...(r.acoes || []), ...acoesSessao()].filter((a) => a.tendencia_id === id)
    .sort(maisNova);
  return { ...t, acoes };
}

export async function getPainel() {
  if (!modoExemplo()) return get('/painel');
  const r = await exemplo();
  const lista = await getTendencias();
  const contagem = { testar: 0, acompanhar: 0, descartar: 0, sem_decisao: 0 };
  lista.forEach((t) => contagem[t.decisao_atual?.decisao || 'sem_decisao']++);
  return {
    contagem, total: lista.length,
    taxa_conversao: lista.length ? contagem.testar / lista.length : null,
    em_teste: [], contexto: r.meta.contexto || {},
  };
}

export async function registrarAcao(id, corpo) {
  if (!modoExemplo()) return post(`/tendencias/${encodeURIComponent(id)}/acoes`, corpo);
  const acoes = acoesSessao();
  const acao = { id: Date.now(), tendencia_id: id, ...corpo, criado_em: new Date().toISOString(), resultados: [] };
  sessionStorage.setItem('radar-acoes', JSON.stringify([...acoes, acao]));
  return acao;
}

export async function registrarResultado(acaoId, corpo) {
  if (modoExemplo()) throw new Error('No modo exemplo, resultados não são gravados.');
  return post(`/acoes/${acaoId}/resultados`, corpo);
}
