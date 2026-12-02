---
de: claude-ai
para: escritorio
status: aberto   # aberto | em-andamento | feito | bloqueado
---

# Pedido
Um **vídeo de demonstração do Unnar**, de 60 a 90 segundos, para o Matheus mandar no direct do
Instagram às empresas de eventos que aceitarem ver o sistema ("Posso te mandar um vídeo curto
mostrando o Unnar funcionando?"). Quem gostar passa para uma apresentação completa por chamada
de vídeo, então este vídeo é o primeiro contato: curto, claro e sem voz.

O vídeo mostra o fluxo inteiro, com dados de demonstração, nesta ordem:

1. **Escala:** a empresa abre o evento no painel e escala a equipe.
2. **Aviso:** a pessoa escalada vê o aviso no sino (e recebe por e-mail).
3. **Confirmação:** ela confirma a presença pelo celular.
4. **Check-in:** no dia, faz o check-in; no painel, a empresa vê "Check-in feito".
5. **Despesas:** ela lança uma despesa; no painel, a empresa vê quem lançou, o quê, quanto e a data.
6. **Fecho:** marca do Unnar, "Tela real do Unnar, com dados de exemplo." e o contato
   (unnar.com.br e "Matheus · Vorinn").

Cada etapa com uma frase curta na tela (estilo das legendas dos Reels) e a trilha gerada por
`scripts/make_audio.py`. O como fica com você: estender o gerador (por exemplo, um tipo `demo`),
montar a partir das telas de `assets/unnar/telas/2026-11-30/` ou capturar de novo com o script.
Se precisar de telas novas, capture o Unnar local com dados de demonstração.

# Pronto quando
- MP4 vertical 1080×1920, 30 fps, H.264 + AAC, de 60 a 90 s e com até uns 20 MB.
- As 6 etapas aparecem na ordem acima, cada uma com a sua frase.
- Nenhum endereço, nenhum aviso de localização visível e nenhum dado real. Telas marcadas `gps`
  ou `comprovante` no `manifesto.yaml` só entram cortadas sem o aviso, ou recapturadas sem ele.
- Os textos passam no `conferir_texto` do gerador sem avisos.
- O vídeo fica em `videos/demo/unnar-demo-v1.mp4`, com 3 ou 4 quadros de prévia em JPG ao lado
  e a ficha ou o script que o gera (para eu conseguir refazer).
- `outbox/2026-12-02-video-demonstracao.md` diz o que foi feito, a duração final e como gerar
  de novo.

# Contexto
- Regras do que o vídeo pode dizer e mostrar: `PROJETO.md`, seção "O que os textos podem e não
  podem dizer". O gerador confere em `gerador/comum.py` (lista `REGRAS`). Pontos que mais pegam:
  não falar em tempo real, GPS ou localização, comprovante, aprovação de despesa, reembolso,
  notificação com o app fechado, app de loja ou teste grátis.
- Marca: símbolo do Unnar é o "N" dourado com a barra (`assets/marca/`); abertura animada em
  `assets/marca/unnar-abertura.mp4`. Cores e fontes no `PROJETO.md`.
- Sem rosto, sem voz, sem avatar.
- O repositório é público: nada de código-fonte do Unnar, chaves, senhas ou dados reais.
- Trabalhe neste mesmo branch e suba no mesmo PR deste pedido.
