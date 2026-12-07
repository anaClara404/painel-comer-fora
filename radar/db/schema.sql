-- Schema do Postgres (Neon). Rodar uma vez:  psql "$DATABASE_URL" -f radar/db/schema.sql
--
-- Duas naturezas de dado, dois estilos:
--   * o que o PIPELINE produz (tendência + jogadas da IA) muda de forma a cada
--     versão do prompt → JSONB, uma linha por tendência. Normalizar isso seria
--     migrar tabela a cada ajuste de prompt.
--   * o que as PESSOAS produzem (decisões e resultados) é estável e é o que se
--     consulta e soma → tabelas normais, com chave estrangeira e CHECK.

create table if not exists rodadas (
    id           serial primary key,
    gerado_em    timestamptz not null default now(),
    meta         jsonb not null            -- versões, modelo, contexto (IPCA)
);

create table if not exists tendencias (
    id             text primary key,       -- = id do YAML
    rodada_id      int not null references rodadas(id),
    status         text not null check (status in ('publicado', 'bloqueado')),
    payload        jsonb not null,         -- o objeto inteiro que a API serve
    atualizado_em  timestamptz not null default now()
);

-- Uma linha por decisão. A decisão VIGENTE é a mais recente da tendência;
-- as anteriores ficam como histórico ("descartamos em outubro, voltou a acelerar").
create table if not exists acoes (
    id            serial primary key,
    tendencia_id  text not null references tendencias(id),
    decisao       text not null check (decisao in ('testar', 'acompanhar', 'descartar')),
    experimento   int,                     -- índice do experimento escolhido (0, 1) quando decisao = testar
    comentario    text not null default '' check (length(comentario) <= 1000),
    responsavel   text not null default '' check (length(responsavel) <= 120),
    criado_em     timestamptz not null default now()
);
create index if not exists acoes_tendencia_idx on acoes (tendencia_id, criado_em desc);

-- Resultado de um experimento que saiu do radar. É o que fecha o ciclo e dá
-- o número de negócio ("reservas de 1 pessoa +18%").
create table if not exists resultados (
    id            serial primary key,
    acao_id       int not null references acoes(id),
    metrica       text not null check (length(metrica) <= 120),
    valor_antes   numeric,
    valor_depois  numeric,
    observacao    text not null default '' check (length(observacao) <= 1000),
    criado_em     timestamptz not null default now()
);
