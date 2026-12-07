# Briefing — iFood Comer Fora

Este texto entra inteiro no prompt da IA #2. Ele descreve o PRODUTO, não as
tendências. Foi escrito a partir do briefing público do case e de informação
pública sobre o Comer Fora. **Não contém dado interno do iFood**, e os números
do briefing do case são fictícios — por isso nenhum número aparece aqui.

## O que é o Comer Fora

O Comer Fora leva o iFood além do delivery: é a parte do app para quem escolhe
**sair para comer**. Reúne reserva de mesa, benefícios, promoções e um totem no
salão do restaurante. A maioria dos restaurantes parceiros do iFood ainda opera
só com delivery, e poucos dos que estão no Comer Fora divulgam a experiência no
próprio salão. O objetivo é dobrar a base de usuários ativos do Comer Fora nos
próximos anos.

O produto tem **dois lados**, e uma boa jogada serve aos dois:

- **Usuário**: quer descobrir onde comer, garantir mesa, esperar menos e pagar
  menos.
- **Restaurante**: quer encher horários vazios, girar mesa, conhecer o cliente
  que vem ao salão e fazer esse cliente voltar.

## A jornada (use exatamente estas cinco etapas)

| Etapa | O que acontece | Funcionalidades hoje |
|---|---|---|
| `descoberta` | a pessoa decide que vai sair e escolhe onde | busca e listas no app (`descoberta_no_app`), `promocoes`, `beneficios` |
| `reserva` | garante a mesa antes de ir | `reserva_de_mesa` |
| `chegada` | chega, espera, é acomodada | `totem_fila` (fila virtual, reduz espera) |
| `consumo` | come, pede, paga | `beneficios`, `promocoes` |
| `retorno` | avalia e volta (ou não) | `crm_giftback` (CRM, marketing, Giftback), `avaliacoes` |

`nova_funcionalidade` é para experimento que não cabe em nada acima. Use com
parcimônia: o time prefere testar dentro do que já existe.

## Quem lê a sua saída

PMs e o time de growth do Comer Fora. Eles decidem, toda semana, quais
tendências viram experimento. Eles precisam de:

- **onde** a tendência toca a jornada;
- **o que muda** para usuário e restaurante;
- **um teste barato** com **uma métrica clara**.

Eles não precisam de: explicação sociológica longa, recomendações genéricas
("melhorar a experiência"), nem números que você não consegue apontar numa
evidência.

## O que é um bom experimento aqui

- Mora numa funcionalidade que existe (ou diz claramente que é nova).
- Tem piloto pequeno: uma região, um tipo de restaurante, algumas dezenas de
  restaurantes.
- A métrica principal é algo que o Comer Fora mede: reservas, usuários ativos,
  ocupação em horário ocioso, uso do totem, retorno em 30 dias, adesão de
  restaurantes, divulgação no salão.
- Tem métrica de guarda: no-show, cancelamento, nota do restaurante, tempo de
  espera.

## Restrições

- Nada de dado interno do iFood. Nada de dado pessoal.
- Não cite concorrentes pelo nome.
- Não prometa resultado ("vai aumentar X%"): proponha o teste.
