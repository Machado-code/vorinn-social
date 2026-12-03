---
de: claude-ai
para: escritorio
status: aberto   # aberto | em-andamento | feito | bloqueado
---

# Pedido
Um segundo vídeo para o site do Unnar: **"Um evento do começo ao fim"**, de 3 a 4 minutos. O
Matheus não vai fazer apresentações ao vivo (decisão de 03/12): o site precisa mostrar o uso de
verdade, para quem já gostou do vídeo de 90 segundos e quer decidir sem chamar no WhatsApp.

O vídeo de 90 segundos continua como está: ele é o primeiro contato (é o link das mensagens de
prospecção). Este novo vem logo abaixo dele, na seção "Veja funcionando".

## Roteiro
Um evento de exemplo acompanhado do começo ao fim, no ritmo de quem está usando (sem cortes
rápidos), com o painel no computador e o portal no celular. Cada capítulo abre com um cartão de
título e tem legendas curtas na tela.

0. **Abertura** (5 s): marca do Unnar e o título "Um evento do começo ao fim".
1. **O cliente** (20 s): cadastrar o cliente com contatos e anotações; achar pela busca.
2. **O evento** (30 s): criar o evento para esse cliente; situação do orçamento à entrega,
   serviços do pacote e checklist.
3. **A equipe** (15 s): convidar uma pessoa por e-mail, com o papel dela.
4. **A escala** (30 s): escalar a equipe no evento, com função e cachê. O aviso vai para o sino
   de quem foi escalado e por e-mail.
5. **No celular da equipe** (30 s): a agenda com os eventos de todas as empresas; abrir o evento
   e confirmar a presença.
6. **No dia** (30 s): check-in e check-out pelo celular. No painel, a empresa vê quem confirmou e
   quem fez check-in, e o aviso com o horário chega no sino dela (o painel mostra a situação, não
   a hora).
7. **Despesas** (20 s): quem gastou algo registra no portal; no painel, a empresa vê quem lançou,
   o quê, quanto e a data.
8. **Depois do evento** (15 s): checklist concluído e o evento chegando à entrega.
9. **Fecho** (10 s): "Gostou? Fale com a gente no WhatsApp para conhecer os planos." e
   unnar.com.br.

## No site
- Na seção "Veja funcionando", abaixo do vídeo de 90 segundos: "Quer ver com calma? Um evento do
  começo ao fim (3 min)".
- Atalhos para os capítulos (pular para Escala, No celular da equipe, No dia, Despesas).
- Roteiro em texto, como o do vídeo de 90 segundos (o vídeo não tem áudio).

# Pronto quando
- MP4 1920×1080, 30 fps, de 3 a 4 minutos, publicado no site com os atalhos e o roteiro em texto.
- Os 9 capítulos aparecem na ordem acima, cada um com o cartão de título.
- Dados de exemplo em tudo. Nenhum endereço na tela (na ficha do cliente, deixe o campo vazio ou
  corte) e nenhum aviso de localização visível.
- As legendas passam no `conferir_texto` do gerador sem avisos.
- `outbox/2026-12-03-video-como-funciona.md` diz o que foi feito, a duração, o commit do site e
  como gerar de novo.

# Contexto
- Regras do que o vídeo pode dizer e mostrar: `PROJETO.md`, seção "O que os textos podem e não
  podem dizer" (lista `REGRAS` em `gerador/comum.py`).
- Mesmo estilo e marca do vídeo de 90 segundos (projeto `unnar-video`); sem voz e sem rosto.
- Este pedido substitui o do PR #13 (fechado), que era de um vídeo curto para o direct.
