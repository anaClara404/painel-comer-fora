"""
Campos da IA #2 — "Jogadas para o Comer Fora".

A IA #2 recebe UMA tendência (nome, descrição, Tamanho, Aceleração) e as
evidências que a IA #1 aprovou, e devolve um objeto `JogadasComerFora`.

O que cada bloco responde para o time de produto/growth:

    frase_produto        "o que isso significa para nós", em uma frase
    etapas               ONDE a tendência toca a jornada do Comer Fora
                         (Descoberta → Reserva → Chegada → Consumo → Retorno)
    usuario              o que muda para quem sai para comer
    restaurante          o que muda para o restaurante parceiro
    experimentos         o que testar, como, e qual número diz se funcionou
    riscos_de_leitura    por que a tendência pode NÃO valer para o Comer Fora
    confianca            quanto o time deve confiar nessa leitura

POR QUE NÃO HÁ LIMITES (max_length etc.) NOS MODELOS
-----------------------------------------------------
Este módulo vira o JSON Schema que vai no prompt de sistema do DeepSeek (o modo
JSON da API não impõe schema; a resposta é validada contra este pydantic).
Restrição de tamanho e de quantidade dentro do schema o modelo trata como
sugestão. Por isso o schema descreve só a FORMA, e os limites ficam em
`validar.py` — onde viram uma lista de erros que volta para o modelo numa
segunda tentativa. Um limite que só existe no schema falha em silêncio; um
limite no validador aparece.

`Field(description=...)` fica: o modelo lê a descrição como instrução de campo.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

# --- vocabulário fechado ------------------------------------------------------
# Os mesmos valores aparecem no front (public/js/rotulos.js) e no banco
# (radar/db/schema.sql). Mudou aqui, mude lá.

Etapa = Literal["descoberta", "reserva", "chegada", "consumo", "retorno"]
ETAPAS: tuple[str, ...] = ("descoberta", "reserva", "chegada", "consumo", "retorno")

Lado = Literal["usuario", "restaurante", "ambos"]
Intensidade = Literal["alta", "media", "baixa"]
Esforco = Literal["baixo", "medio", "alto"]
Direcao = Literal["aumentar", "reduzir"]
Confianca = Literal["alta", "media", "baixa"]

# As funcionalidades que o Comer Fora já tem (briefing do case) + a porta de
# saída para algo novo. Obriga o experimento a dizer ONDE no produto ele mora.
Funcionalidade = Literal[
    "reserva_de_mesa",
    "beneficios",
    "promocoes",
    "totem_fila",
    "crm_giftback",
    "avaliacoes",
    "descoberta_no_app",
    "nova_funcionalidade",
]


# --- blocos --------------------------------------------------------------------


class ImpactoEtapa(BaseModel):
    etapa: Etapa = Field(description="Etapa da jornada do Comer Fora que a tendência afeta.")
    intensidade: Intensidade = Field(description="Quanto a tendência muda essa etapa.")
    porque: str = Field(description="Uma ou duas frases: o mecanismo que liga a tendência a esta etapa.")
    evidencias: list[str] = Field(description="IDs das evidências que sustentam a ligação, ex.: ['E2', 'E5'].")


class LadoUsuario(BaseModel):
    quem: str = Field(description="O segmento de pessoas que vive a tendência, descrito pelo comportamento (não por dado pessoal).")
    dor_ou_desejo: str = Field(description="O que essa pessoa quer ou o que a impede de sair para comer hoje.")
    evidencias: list[str] = Field(description="IDs das evidências.")


class LadoRestaurante(BaseModel):
    perfil: str = Field(description="Tipo de restaurante mais exposto à tendência (formato, ticket, horário).")
    oportunidade: str = Field(description="O que o restaurante ganha se responder à tendência.")
    barreira: str = Field(description="O que impediria o restaurante de aderir (custo, operação, espaço).")
    evidencias: list[str] = Field(description="IDs das evidências.")


class Metrica(BaseModel):
    nome: str = Field(description="Nome curto da métrica.")
    definicao: str = Field(description="Como calcular: numerador, denominador e janela de tempo.")
    direcao: Direcao = Field(description="Se o sucesso é a métrica subir ou cair.")


class Experimento(BaseModel):
    titulo: str = Field(description="Nome curto do experimento.")
    hipotese: str = Field(description="No formato 'Se ..., então ..., porque ...'.")
    lado: Lado = Field(description="Quem o experimento atinge.")
    etapa: Etapa = Field(description="Etapa da jornada em que o experimento acontece. Deve estar entre as etapas listadas.")
    funcionalidade: Funcionalidade = Field(description="Funcionalidade do Comer Fora em que o experimento mora.")
    mecanica: str = Field(description="O que muda no produto, concretamente, para quem participa do teste.")
    piloto: str = Field(description="Recorte do teste: região, tipo de restaurante, tamanho aproximado.")
    duracao_semanas: int = Field(description="Duração do teste em semanas.")
    metrica_principal: Metrica = Field(description="O número que diz se funcionou.")
    metricas_guarda: list[Metrica] = Field(description="Métricas que não podem piorar (ex.: no-show, nota do restaurante).")
    esforco: Esforco = Field(description="Esforço de produto/engenharia para rodar o teste.")


class JogadasComerFora(BaseModel):
    frase_produto: str = Field(description="A tendência traduzida em uma frase para o time de produto do Comer Fora.")
    etapas: list[ImpactoEtapa] = Field(description="De 1 a 3 etapas da jornada, da mais para a menos afetada, sem repetir etapa.")
    usuario: LadoUsuario
    restaurante: LadoRestaurante
    experimentos: list[Experimento] = Field(description="1 ou 2 experimentos, do mais barato para o mais caro.")
    riscos_de_leitura: list[str] = Field(description="1 a 3 motivos pelos quais a tendência pode não valer para o Comer Fora (modismo, viés de fonte, recorte regional).")
    confianca: Confianca = Field(description="Confiança na leitura, dada a quantidade e a diversidade das evidências.")
    justificativa_confianca: str = Field(description="Por que essa confiança, em uma frase.")


# --- limites (aplicados em validar.py) -----------------------------------------

LIMITES_TEXTO: dict[str, int] = {
    "frase_produto": 160,
    "etapas.porque": 240,
    "usuario.quem": 120,
    "usuario.dor_ou_desejo": 280,
    "restaurante.perfil": 120,
    "restaurante.oportunidade": 280,
    "restaurante.barreira": 200,
    "experimentos.titulo": 80,
    "experimentos.hipotese": 300,
    "experimentos.mecanica": 320,
    "experimentos.piloto": 160,
    "metrica.nome": 60,
    "metrica.definicao": 220,
    "riscos_de_leitura": 200,
    "justificativa_confianca": 220,
}

LIMITES_LISTA: dict[str, tuple[int, int]] = {
    "etapas": (1, 3),
    "experimentos": (1, 2),
    "metricas_guarda": (1, 2),
    "riscos_de_leitura": (1, 3),
    "evidencias": (1, 6),
}

DURACAO_SEMANAS: tuple[int, int] = (2, 12)
