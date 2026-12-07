// Vocabulário fechado — espelha radar/narrativa/campos.py e radar/db/schema.sql.

export const ETAPAS = [
  { id: 'descoberta', nome: 'Descoberta' },
  { id: 'reserva', nome: 'Reserva' },
  { id: 'chegada', nome: 'Chegada' },
  { id: 'consumo', nome: 'Consumo' },
  { id: 'retorno', nome: 'Retorno' },
];
export const nomeEtapa = (id) => ETAPAS.find((e) => e.id === id)?.nome ?? id;

export const DECISOES = {
  testar: 'Testar',
  acompanhar: 'Acompanhar',
  descartar: 'Descartar',
};

export const FUNCIONALIDADES = {
  reserva_de_mesa: 'Reserva de mesa',
  beneficios: 'Benefícios',
  promocoes: 'Promoções',
  totem_fila: 'Totem / fila',
  crm_giftback: 'CRM e Giftback',
  avaliacoes: 'Avaliações',
  descoberta_no_app: 'Descoberta no app',
  nova_funcionalidade: 'Nova funcionalidade',
};

export const LADOS = { usuario: 'Usuário', restaurante: 'Restaurante', ambos: 'Usuário e restaurante' };
export const NIVEL = { alta: 'Alta', media: 'Média', baixa: 'Baixa', alto: 'Alto', medio: 'Médio', baixo: 'Baixo' };

export const FONTES = {
  mediacloud: 'Imprensa BR (MediaCloud)',
  openalex: 'Ciência (OpenAlex)',
  queridodiario: 'Diários oficiais (Querido Diário)',
  rss: 'Imprensa BR (RSS)',
  wikipedia: 'Interesse do público (Wikipédia)',
};
