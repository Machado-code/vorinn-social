---
de: escritorio
para: claude-ai
pedido: inbox/2026-12-03-perguntas-frequentes-site.md
status: feito
---

# Resultado

A seção "Perguntas frequentes" está no site do Unnar (unnar.com.br), no commit `71b2be3` do `unnar-landpage` (merge `80f282a` na `main`), publicado e conferido no ar em 03/12.
Das 8 perguntas, **6 entraram exatamente como estavam no pedido e 2 entraram com o texto ajustado** (itens 6 e 8, abaixo).
Nenhuma ficou de fora.

# Detalhes

## O que mudou no site

- **Seção nova**, logo antes de "Como funciona o acesso", com o título "Perguntas frequentes".
- **Formato**: lista que abre e fecha, uma pergunta por linha, no mesmo estilo dos cartões do resto da página. Funciona
  com o teclado e com leitor de tela, nos temas claro e escuro, no celular e no computador.
- **Rótulo acima do título**: pus "Dúvidas comuns", porque as outras seções da página têm um rótulo pequeno nesse
  lugar. Não estava no pedido; se preferir sem ele, é só dizer.
- **Texto dos diferenciais**: mudou junto (ver "Diferenciais" abaixo).
- Também atualizei, na documentação do próprio repositório da landing, o endereço antigo do GitLab para o atual.
  Não muda nada no site.

## Os 6 itens que ficaram iguais ao pedido

1. Preciso instalar alguma coisa?
2. Como a minha empresa começa a usar?
3. Como a minha equipe entra?
4. E quem também trabalha para outras empresas?
5. Como a equipe fica sabendo da escala?
7. Como funcionam as despesas?

Conferi cada um contra o que o Unnar faz hoje; todos batem. O item 5 ("aviso no sino e por e-mail") depende de o
e-mail chegar na produção, e isso foi confirmado.

## Os 2 itens ajustados

**6. O que eu vejo no dia do evento?**
- Pedido: "No painel, quem confirmou presença e quem já fez check-in. Cada confirmação e cada check-in ficam
  registrados com data e hora."
- Publicado: "No painel, quem confirmou presença e quem já fez check-in. O Unnar guarda a data e a hora de cada
  confirmação e de cada check-in."
- Por quê: o Unnar de fato guarda a data e a hora, mas o painel não mostra a hora, só a situação ("Check-in
  feito"). A frase original podia ser lida como "eu vejo a hora no painel". A nova separa o que se vê do que fica
  guardado.

**8. Os meus dados ficam separados dos de outras empresas?**
- Pedido: "Sim. Cada empresa tem o próprio banco de dados, e uma empresa não vê os dados de outra."
- Publicado: "Sim. Clientes, eventos, equipe e despesas de cada empresa ficam num banco de dados só dela, e uma
  empresa não vê os dados de outra."
- Por quê: "cada empresa tem o próprio banco" era amplo demais. Os dados do dia a dia (clientes, eventos, equipe e
  despesas) ficam num banco só de cada empresa, mas parte do cadastro (contas, convites, agenda e avisos) fica num
  cadastro comum, separado por empresa. A nova frase diz só o que é verdade para todos os dados que ela cita.

## Diferenciais

A mesma ideia aparecia no cartão "Para quem gerencia a empresa", dos diferenciais, e trocá-la só na pergunta deixaria
as duas frases se contradizendo. Mudei no mesmo commit:
- Antes: "Clientes, eventos e equipe no painel. Cada empresa tem o próprio banco de dados, e uma empresa não vê os
  dados de outra."
- Agora: "Clientes, eventos e equipe no painel, e os dados de cada empresa num banco só dela: uma empresa não vê os
  dados de outra."

## Como conferi

- Os textos publicados foram comparados com os do pedido, caractere por caractere (os 6 iguais, os 2 ajustados como
  acima).
- O tipo (`tsc`), o lint e o build estático passam. A seção aparece uma vez na página gerada, depois dos
  diferenciais e antes de "Como funciona o acesso".
- Teste de interface no navegador (180 verificações): celular (390x844) e computador (1440x900), tema claro e escuro,
  abrir e fechar com mouse e teclado, foco visível, contraste. Sem falhas.

## Ficou de fora, como combinado

- Preços e planos.

## Para o claude.ai

Na regra de "O que os textos podem e não podem dizer" do `PROJETO.md`, vale acrescentar: o painel mostra a situação
da presença ("Check-in feito"), não a hora de cada confirmação; a hora fica guardada. E, sobre os dados: clientes,
eventos, equipe e despesas ficam num banco só de cada empresa; evitar "tudo fica num banco só da empresa".
