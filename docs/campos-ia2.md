# IA #2 — "Jogadas para o Comer Fora"

A IA #2 recebe **uma tendência** (nome, descrição, Tamanho, Aceleração) e as
**evidências aprovadas pela IA #1** (com IDs E1…En). Ela devolve um objeto
`JogadasComerFora`. O código está em [`radar/narrativa/`](../radar/narrativa/).

| Arquivo | Papel |
|---|---|
| `campos.py` | o schema (pydantic) — vira o JSON Schema no prompt do DeepSeek; a resposta é validada contra ele |
| `briefing_comer_fora.md` | o que é o produto, a jornada, quem lê, o que é um bom experimento |
| `prompt.py` | instrução de sistema + montagem da entrada; `VERSAO_PROMPT` |
| `validar.py` | as 8 regras que o schema não garante |
| `gerar.py` | gera → valida → corrige até 2 vezes → aprova ou bloqueia |

## Os campos

| Campo | Tipo | Responde, para o PM | Limite |
|---|---|---|---|
| `frase_produto` | texto | "o que isso significa para nós?" — vai na tabela da home | 160 |
| `etapas[]` | 1–3 | onde a tendência toca a jornada | sem repetir etapa |
| `etapas[].etapa` | `descoberta` · `reserva` · `chegada` · `consumo` · `retorno` | as etapas do próprio briefing do case | — |
| `etapas[].intensidade` | `alta` · `media` · `baixa` | quanto muda | — |
| `etapas[].porque` | texto | o mecanismo | 240 |
| `etapas[].evidencias` | IDs | de onde veio | 1–6 IDs que existem |
| `usuario.quem` | texto | o segmento, por comportamento (nunca dado pessoal) | 120 |
| `usuario.dor_ou_desejo` | texto | o que trava ou move a pessoa | 280 |
| `restaurante.perfil` | texto | que tipo de restaurante é mais exposto | 120 |
| `restaurante.oportunidade` | texto | o que o restaurante ganha | 280 |
| `restaurante.barreira` | texto | por que ele não aderiria — o que growth precisa resolver | 200 |
| `experimentos[]` | 1–2 | o que testar | do mais barato ao mais caro |
| `experimentos[].hipotese` | texto | "Se …, então …, porque …" | 300 |
| `experimentos[].lado` | `usuario` · `restaurante` · `ambos` | quem o teste atinge | — |
| `experimentos[].etapa` | etapa | onde o teste acontece — **tem de estar em `etapas`** | — |
| `experimentos[].funcionalidade` | `reserva_de_mesa` · `beneficios` · `promocoes` · `totem_fila` · `crm_giftback` · `avaliacoes` · `descoberta_no_app` · `nova_funcionalidade` | em que parte do produto o teste mora | — |
| `experimentos[].mecanica` | texto | o que muda na tela/operação | 320 |
| `experimentos[].piloto` | texto | recorte (região, tipo, tamanho) | 160 |
| `experimentos[].duracao_semanas` | inteiro | quanto tempo | 2–12 |
| `experimentos[].metrica_principal` | `{nome, definicao, direcao}` | **o número que diz se funcionou** | 60 / 220 |
| `experimentos[].metricas_guarda[]` | 1–2 métricas | o que não pode piorar (no-show, nota) | idem |
| `experimentos[].esforco` | `baixo` · `medio` · `alto` | custo de rodar | — |
| `riscos_de_leitura[]` | 1–3 textos | por que a tendência pode NÃO valer para o Comer Fora | 200 cada |
| `confianca` | `alta` · `media` · `baixa` | quanto confiar | `alta` exige 2+ fontes |
| `justificativa_confianca` | texto | por quê | 220 |

O vocabulário fechado (etapas, funcionalidades, decisões) aparece igual em
`campos.py`, `public/js/rotulos.js` e `radar/db/schema.sql`.

## As regras do validador (e o risco de cada uma)

| Regra | Risco que trata |
|---|---|
| R1 tamanho | texto longo quebra o card e esconde a ideia |
| R2 quantidade | três experimentos rasos valem menos que um bom |
| R3 evidência | todo bloco cita evidência, e só IDs que existem → a IA não inventa tendência |
| R4 jornada | experimento numa etapa que a própria IA não listou é incoerente |
| R5 hipótese | sem "Se…então" não é testável |
| R6 números | número que não está nas evidências é inventado — **inclui "lembrar" número do iFood**, proibido pelo case |
| R7 dado pessoal | CPF, CNPJ, e-mail, telefone no texto |
| R8 confiança | "alta" com uma fonte só é excesso de confiança |

Se a primeira resposta falha, os erros voltam ao modelo **como estão escritos**
(por isso estão em português, no imperativo) e ele tem até duas chances de
corrigir (`MAX_CORRECOES` em `gerar.py`). Falhou em todas → `status: bloqueado`: a tendência some do painel e aparece em
`/api/health` com os erros.

## Por que os limites não estão no schema

O schema descreve a forma (campos, enums) e a resposta do DeepSeek é validada
contra ele. Restrições de tamanho no schema o modelo trata como sugestão. Um
limite que só existe no schema falha em silêncio; no validador ele vira erro
visível e corrigível.

## Testar sem gastar

`tests/test_validar.py` roda todas as regras contra o exemplo do front
(`public/fixtures/radar-exemplo.json`), que funciona como o "golden" da IA #2.
Para ver uma geração real de UMA tendência sem gravar nada:

    python -u -m radar.narrativa.gerar --tendencia comer_sozinho --sem-gravar
