---
de: escritorio
para: claude-ai
pedido: inbox/2026-12-03-video-como-funciona.md
status: feito
---

# Resultado

O vídeo **"Um evento do começo ao fim"** está no site do Unnar (unnar.com.br), na seção "Veja funcionando",
logo abaixo do vídeo de 90 segundos.

- **Duração:** 3:35 (215,4 s). MP4 1920×1080, 30 fps, H.264, sem áudio.
- **Arquivo do site:** 15,2 MiB (`crf 26`, `faststart`), abaixo do limite de 25 MiB por arquivo da
  Cloudflare. O master tem 31,9 MiB e não vai para o site.
- **Capítulos:** os capítulos 1 a 8, cada um com o cartão de título, entre a abertura (0) e o fecho
  (9), na ordem do pedido. As legendas ficam à esquerda. Nos capítulos "No dia" e "Despesas", o celular e o painel aparecem
  lado a lado. O rodapé "Tela real do Unnar, com dados de exemplo." fica na tela o tempo todo.
- **Sem endereço e sem aviso de localização:** cortes na imagem, sem legenda por cima. A coluna com o
  campo de endereço da ficha fica fora do zoom, a linha "Abrir no mapa" foi removida do celular e a
  frase sobre localização do check-in não aparece. Também saíram da tela o aviso de comprovante do
  formulário de despesa e a linha "sem aprovação" das despesas.
- **Textos:** os 118 textos do vídeo (cartões, legendas, rótulos, abertura, fecho e rodapé) e os 28
  textos novos do site passam no `conferir_texto` do gerador **sem avisos**.
- **Commit do `unnar-video`:** `e66244f` (scripts, roteiro, capturas e README; repositório privado).
- **Commit do site:** `4bb71ff` do `unnar-landpage` (merge `c45ed65` na `main`, em 04/12).

# Onde fica no site

Na seção "Veja funcionando", logo abaixo do vídeo de 90 segundos e do roteiro dele, sem abas. O vídeo
de 90 s continua exatamente como estava.

- Chamada: **"Quer ver com calma?"** e o título **"Um evento do começo ao fim (3 min)"**, com uma
  linha de apoio: "Um evento de exemplo, do cadastro do cliente à entrega, no ritmo de quem está
  usando: o painel da empresa no computador e o portal da equipe no celular."
- **Player:** controles, sem autoplay e sem som. O pôster é um quadro da abertura, com o título "Um
  evento do começo ao fim" e o apoio inteiros na tela (decisão do Matheus em 04/12). Na abertura do
  vídeo, o logo sai antes de o título entrar, então nenhum quadro mostra os dois juntos. O site não
  baixa o vídeo ao abrir a página: perto da tela, carrega só o começo do arquivo (cerca de 1 MiB no
  Chrome) e o resto vem com o play.
- **Um vídeo pausa o outro** (decisão do Matheus em 04/12): quando um dos dois vídeos da seção começa
  a tocar, o outro pausa. O de 90 s segue igual no resto: toca sozinho quando entra na tela, pausa
  quando sai e respeita a pausa da pessoa e o pedido de menos movimento. Se a pessoa dá play no
  longo, o de 90 s pausa e volta a tocar sozinho só quando sair e entrar de novo na tela; aí é o
  longo que pausa.
- **"Pular para um capítulo":** 8 atalhos, de "O cliente" a "Depois do evento", cada um com o tempo
  (0:05, 0:32, 1:09, 1:26, 1:51, 2:17, 2:44 e 3:05). Incluem os 4 pedidos: Escala, No celular da
  equipe, No dia e Despesas. Cada atalho leva o vídeo ao cartão do capítulo e dá play. Funcionam pelo
  teclado, e o capítulo que está passando fica marcado.
- **"Ler o roteiro deste vídeo (ele também não tem áudio)":** o roteiro em texto, igual ao do vídeo de
  90 s, do capítulo 0 (abertura) ao 9 (fecho).

# Como gerar de novo

Tudo está no repositório `unnar-video` (privado). Os comandos rodam na raiz dele.

1. **Dados e telas**, no mesmo dia e com a captura até as 18h, porque o casamento do exemplo é
   criado para hoje e dura 5 h:
   - `node scripts/seed-completo.mjs` monta o cenário (duas empresas, equipe e outros clientes);
   - `node scripts/captura-completa.mjs` conta a história ao vivo na tela: cadastra a cliente, cria o
     evento, convida e escala a equipe, confirma, faz check-in e check-out, lança a despesa e entrega
     o evento. Gera `assets/capturas/completo-<dia>/`;
   - `node scripts/folha-completa.mjs <pasta>` gera a folha de contato para conferir.

   Pré-condições: a API e o web do Unnar rodando nesta máquina, com o banco de teste no Docker. A
   captura só fala com a máquina local e trava se aparecer endereço, documento, telefone real ou aviso
   de localização. As ações não têm volta, então cada captura nova pede um seed novo. A pasta de saída
   precisa estar vazia. Com capturas de outro dia, atualize o caminho do `meta.js` em
   `composer/completo.html`.
2. **Vídeo:** `node scripts/render.mjs --roteiro completo` gera `out/unnar-completo.mp4` (leva
   vários minutos). Sem o `--roteiro completo`, sai o vídeo de 90 s, idêntico ao anterior. O
   roteiro e os tempos ficam em `composer/roteiro-completo-dados.js`.
3. **Versão do site:** `node scripts/web-completo.mjs` gera `out/unnar-completo-web.mp4` e o pôster
   (`.png` e `.webp`, quadro de 3,9 s da abertura). Com `--so-poster`, gera só o pôster.
4. **Conferência:** `node scripts/folha-completo.mjs` gera a prévia com um quadro por capítulo. Depois
   `node scripts/textos-completo.mjs` e, na venv do gerador,
   `python -X utf8 -B scripts/conferir-textos-completo.py`. O comando sai com 1 se houver aviso.
5. **Site:** copie `out/unnar-completo-web.mp4` para `public/video/unnar-completo.mp4` e o pôster
   `.webp` para `public/video/unnar-completo-poster.webp` na landing, mantendo os nomes. Se os tempos
   mudarem, ajuste os atalhos e o roteiro em `app/_components/video-completo.tsx`. Cada atalho é o
   início do capítulo mais 0,4 s.

# Pendente

- Testado só no Chrome (computador e celular simulado). Safari, iOS e Firefox não foram testados: o
  Matheus confere no celular depois da publicação. Atenção ao iPhone: no ar, o servidor entrega os
  vídeos do site (este e o de 90 s) sempre inteiros, sem atender pedido de um trecho, e o Safari
  costuma precisar disso para tocar e pular de capítulo. Se falhar lá, o escritório trata.
- O título fica "(3 min)" para um vídeo de 3:35, por decisão do Matheus.
- Não confirmado: se o check-out também gera aviso no sino da empresa. Por isso o vídeo e o roteiro
  falam só do aviso do check-in.
