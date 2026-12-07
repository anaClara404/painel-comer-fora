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

// Escrita (POST e DELETE): se a API pedir o código do time (401), pergunta uma vez e repete.
async function escrever(metodo, caminho, corpo, tentouToken = false) {
  const headers = { 'Content-Type': 'application/json' };
  const token = localStorage.getItem(CHAVE_TOKEN);
  if (token) headers['X-Radar-Token'] = token;
  const r = await fetch(API + caminho, { method: metodo, headers, body: corpo === undefined ? undefined : JSON.stringify(corpo) });
  if (r.status === 401 && !tentouToken) {
    const codigo = prompt('Código do time para registrar decisões:');
    if (!codigo) throw new Error('sem código do time');
    localStorage.setItem(CHAVE_TOKEN, codigo.trim());
    return escrever(metodo, caminho, corpo, true);
  }
  if (!r.ok) throw new Error(`${r.status} em ${caminho}: ${await r.text()}`);
  return r.status === 204 ? null : r.json();
}
const post = (caminho, corpo) => escrever('POST', caminho, corpo);

// --- modo exemplo --------------------------------------------------------------

let _exemplo;
async function exemplo() {
  _exemplo ??= await (await fetch('fixtures/radar-exemplo.json')).json();
  return _exemplo;
}
const excluidasSessao = () => JSON.parse(sessionStorage.getItem('radar-acoes-excluidas') || '[]');
const acoesSessao = () => JSON.parse(sessionStorage.getItem('radar-acoes') || '[]');
// Todas as decisões do modo exemplo: as da fixture + as da sessão, menos as excluídas.
const acoesExemplo = (r) => {
  const fora = new Set(excluidasSessao());
  return [...(r.acoes || []), ...acoesSessao()].filter((a) => !fora.has(a.id));
};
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
  const acoes = acoesExemplo(r);
  return r.tendencias.filter((t) => t.status === 'publicado').map((t) => itemLista(t, acoes));
}

export async function getTendencia(id) {
  if (!modoExemplo()) return get(`/tendencias/${encodeURIComponent(id)}`);
  const r = await exemplo();
  const t = r.tendencias.find((x) => x.id === id && x.status === 'publicado');
  if (!t) throw new Error('404');
  const acoes = acoesExemplo(r).filter((a) => a.tendencia_id === id).sort(maisNova);
  return { ...t, acoes };
}

// Por que a lista está vazia: o pipeline nunca publicou, ou publicou e a IA #2
// bloqueou todas. O front mostra o motivo em vez de uma matriz em branco.
export async function getHealth() {
  if (!modoExemplo()) return get('/health');
  const r = await exemplo();
  const bloq = r.tendencias.filter((t) => t.status !== 'publicado');
  return {
    gerado_em: r.meta.gerado_em, publicadas: r.tendencias.length - bloq.length,
    bloqueadas: bloq.map((t) => ({ id: t.id, erros: t.erros || [] })),
  };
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

export async function excluirAcao(acaoId) {
  if (!modoExemplo()) return escrever('DELETE', `/acoes/${acaoId}`);
  sessionStorage.setItem('radar-acoes-excluidas', JSON.stringify([...excluidasSessao(), Number(acaoId)]));
  return null;
}

export async function registrarResultado(acaoId, corpo) {
  if (modoExemplo()) throw new Error('No modo exemplo, resultados não são gravados.');
  return post(`/acoes/${acaoId}/resultados`, corpo);
}
