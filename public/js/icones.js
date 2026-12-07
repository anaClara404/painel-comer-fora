// Ícones das tendências — usados na matriz, na lista e no detalhe.
import { ETAPAS } from './rotulos.js';

// Cor = etapa principal da tendência (a de maior intensidade; empate → a que vem
// antes na jornada). Desenho = o da etapa, salvo as tendências com ícone próprio.
// Traços simples em SVG 24×24, sem biblioteca de ícones.
export const ICONES = {
  descoberta: '<circle cx="11" cy="11" r="6"/><path d="m20 20-4.5-4.5"/>',
  reserva: '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M9 3v4M15 3v4"/>',
  chegada: '<path d="M12 21s-6-5.6-6-10a6 6 0 0 1 12 0c0 4.4-6 10-6 10z"/><circle cx="12" cy="11" r="2"/>',
  consumo: '<path d="M7 3v8M5 3v5a2 2 0 0 0 4 0V3M7 11v10M16 3c-1.7 1-3 3.2-3 6v3h3v9"/>',
  retorno: '<path d="M4 12a8 8 0 1 0 2.4-5.7L4 8.7"/><path d="M4 4v4.7h4.7"/>',
  // cachorrinho: orelhas caídas dos lados da cabeça, olhos, focinho e boca
  pet: '<path d="M8.2 6.4C5.8 5.6 3.4 7 3.5 10.4c.1 2.2 1.1 3.7 2.4 3.8 1 .1 1.3-1.1 1.2-2.6"/>'
     + '<path d="M15.8 6.4c2.4-.8 4.8.6 4.7 4-.1 2.2-1.1 3.7-2.4 3.8-1 .1-1.3-1.1-1.2-2.6"/>'
     + '<path d="M7 11.6C7 8.1 9.2 6 12 6s5 2.1 5 5.6c0 4.7-2.2 8.2-5 8.2s-5-3.5-5-8.2z"/>'
     + '<circle cx="10" cy="11.2" r=".95" fill="currentColor" stroke="none"/><circle cx="14" cy="11.2" r=".95" fill="currentColor" stroke="none"/>'
     + '<ellipse cx="12" cy="14.1" rx="1.4" ry="1" fill="currentColor" stroke="none"/><path d="M12 15.1v1.2M10.5 16.6c.8.7 2.2.7 3 0"/>',
  // rosto sorrindo
  sorriso: '<circle cx="12" cy="12" r="9"/><path d="M8.3 14.2a4.6 4.6 0 0 0 7.4 0"/>'
     + '<circle cx="9" cy="10" r="1" fill="currentColor" stroke="none"/><circle cx="15" cy="10" r="1" fill="currentColor" stroke="none"/>',
};
export const ICONE_DA_TENDENCIA = { pet_friendly: 'pet', comer_sozinho: 'sorriso' };
const PESO = { alta: 3, media: 2, baixa: 1 };
export function etapaPrincipal(t) {
  return [...t.etapas].sort((a, b) => (PESO[b.intensidade] || 0) - (PESO[a.intensidade] || 0)
    || ETAPAS.findIndex((e) => e.id === a.etapa) - ETAPAS.findIndex((e) => e.id === b.etapa))[0]?.etapa || 'descoberta';
}
// `id` vem de fora porque o detalhe passa as etapas de `jogadas`, não a tendência da lista.
export const iconeDe = (t, id = t.id) => ICONES[ICONE_DA_TENDENCIA[id]] || ICONES[etapaPrincipal(t)];
