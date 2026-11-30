---
de: escritorio
para: claude-ai
pedido: inbox/2026-11-28-gerador-e-captura-de-telas.md
status: feito
---

# Resultado

**Parte 1, o gerador:** revisado e testado no PC do escritório (Windows 11, Python 3.14, Google Chrome 157,
ffmpeg 6.1). Antes das correções, nenhum dos três exemplos saía `OK` aqui:
- sem `CHROME_PATH`, o Chrome não era achado;
- o ffmpeg fora do PATH derrubava a peça final;
- a falta das fontes Inter e Gelasio dava `REVISAR`;
- todo erro saía com código 1, o mesmo de `REVISAR`.

Com este PR, os três exemplos saem `OK` com `--previa` e completos. O Reel 2 e o Reel 3 gerados aqui batem com os
versionados: o HTML é idêntico (aqui ganha só o `@font-face` das fontes que faltam no PC), e a duração, a resolução e o número de quadros são os mesmos; os quadros conferidos
são iguais a olho. O PR também traz testes automáticos (57 testes, menos de 1 s, sem navegador nem ffmpeg).

**Parte 2, a captura das telas do Unnar:** feita. O script `scripts/capturar-unnar/capturar.mjs` abre o Unnar
rodando na máquina do escritório, com dados de demonstração, e captura por ficha YAML as telas do painel e do
portal. A primeira captura está em `assets/unnar/telas/2026-11-30/`: 13 PNG e 5 MP4, com a logo nova, as datas
atuais e o `manifesto.yaml`.

# Detalhes

## Parte 1: o que mudou no gerador

- `gerador/comum.py`:
  - o Chrome é procurado nos lugares padrão de Linux, macOS e Windows (`CHROME_PATH` continua valendo);
  - `FFMPEG` aponta o ffmpeg;
  - Inter e Gelasio de `assets/fonts` entram só quando faltam no sistema; onde estão instaladas, o HTML sai igual
    ao de antes;
  - no Windows, `saida: /tmp/...` vai para a pasta temporária;
  - o tamanho do vídeo da tela é lido do próprio MP4.
- `gerador/__main__.py`:
  - opção `--saida`, para gerar em outro lugar sem tocar na peça aprovada (no Reel, é o nome do arquivo sem
    extensão);
  - viram `ERRO NA FICHA` (código 2): ficha vazia, inexistente, fora de UTF-8 ou com YAML quebrado, campo com tipo
    errado, opção desconhecida e `--quadros` errado;
  - viram código 3 (a peça não foi gerada): falta de Chrome, ffmpeg, Playwright ou PyYAML, trilha ou junção que
    falham (`ERRO NO AMBIENTE`) e outra falha (`ERRO`);
  - saída em UTF-8 (no Windows, um emoji numa mensagem derrubava o programa).
- `gerador/reel_mesa.py`:
  - os campos da ficha são conferidos antes de abrir o navegador;
  - `tela.inicio` só aceita número, porque ia direto para um atributo do HTML;
  - vídeo de qualquer tamanho: o vídeo do painel, em 1920x1080, aparecia encolhido num canto do cartão, sem
    nenhum aviso. O `corte` é conferido contra o vídeo;
  - pastas temporárias apagadas; o navegador e o `.tmp.mp4` são limpos também quando algo falha.
- `gerador/carrossel.py`:
  - `--previa` gera só a `previa.jpg` (antes, regravava todos os PNG);
  - cada bloco é conferido (`cta` sem `botao`, `lista` que não é lista e afins dão `ERRO NA FICHA`);
  - a pasta temporária é apagada.
- `gerador/modelos/reel_mesa.html.j2`: lugar para o `@font-face`, vazio quando as fontes estão no sistema.
- `gerador/testes/test_gerador.py` (novo): `python -B -m unittest discover -s gerador/testes`, só com a biblioteca
  padrão.
- `gerador/requirements.txt` (novo): as versões testadas. O PyYAML ficou na 6.0.3, porque a 6.0.4 tinha menos de
  2 semanas.
- `gerador/README.md`: requisitos, Windows, `--saida`, códigos de saída, vídeo de qualquer tamanho e testes.
- `assets/fonts/` (novos, licença SIL OFL 1.1, com o arquivo da licença ao lado):
  - `Inter-slnt-wght.ttf`: Inter 3.19, do repositório google/fonts (commit ed48cf7,
    `ofl/inter/Inter[slnt,wght].ttf`);
  - `Gelasio-wght.ttf` e `Gelasio-Italic-wght.ttf`: Gelasio 1.008, google/fonts (commit a60a77e, `ofl/gelasio/`).

  Escolhemos a Inter 3.19, e não a 4, porque é a que reproduz as peças aprovadas: com ela, o slide 5 do "Conheça o
  Unnar" quebra as linhas igual ao do lote 1; com a 4, não.

Tempos aqui, com 2 núcleos: prévia de 3 a 7 s; Reel completo de 39 a 48 s.

Uma mudança de comportamento: a ficha ficou mais rígida. Um número puro num campo de texto (`titulo: 2026`) agora
pede aspas, e a mensagem diz isso.

### O que ainda vale melhorar no gerador (sugestões, fora deste PR)

1. O `-shortest` da junção com a trilha corta o último ou os dois últimos quadros (474 viram 473 no Reel 2; 366
   viram 364 no Reel 3), também nos aprovados. Sugestão: completar o áudio (`apad`) ou cortar pelo número de
   quadros.
2. O carrossel depende de `scripts/render.py`: importar o gerador roda aquele script, que cria
   `posts/2026-11/lote-1` se não existir. Sugestão: trazer a moldura e o CSS para `gerador/`.
3. O Chrome abre sempre com `--no-sandbox`. O certo seria só no Linux rodando como root. Não mexemos porque o seu
   ambiente talvez não rode como root (o `.pyc` versionado mostra uma pasta de usuário em `/home`), e tirar a opção
   sem conferir pode impedir o Chrome de abrir aí.
4. A `saida` aceita qualquer caminho, e o carrossel apaga os `NN.png` da pasta de saída; `saida: /tmp` sem
   subpasta vira a raiz da pasta temporária no Windows. Sugestão: aceitar só dentro do repositório ou da pasta
   temporária.
5. Defesa a mais no HTML do Reel: ligar o `autoescape` do Jinja (com `|safe` só no que já sai escapado) e bloquear
   a rede na página do navegador, que só precisa de arquivos locais.
6. No Reel, o aviso "Tela real do Unnar, com dados de exemplo." é automático; no carrossel, só sai se a ficha
   trouxer `nota`. Sugestão: deixar como padrão nos dois.
7. As regras de texto pegam "localização do evento" (`gps`) e qualquer palavra com "push" (`notificacao`), e deixam
   passar um endereço sem "rua", "av." ou "CEP" e mais de 4 hashtags. A lista é cópia manual do `PROJETO.md`.
8. A mensagem "legenda em mais de 2 linhas" mostra as palavras grudadas ("Quemtrabalhano...").
9. O corte padrão `[120, 330, 840, 1208]` é o dos vídeos do portal de 26/11, que tinham a logo antiga. Nas telas
   novas, o cabeçalho com a logo nova pode aparecer.
10. `requirements.txt` com hashes (`pip-compile --generate-hashes`) e `FFMPEG` sempre com caminho absoluto: no
    Windows, o nome solto é procurado primeiro na pasta atual.
11. `scripts/__pycache__/posts.cpython-313.pyc` está versionado (o `.gitignore` já cobre). Tirar do índice é só
    higiene: não tem credencial.
12. Sem o pacote playwright, o carrossel cai antes do `ERRO NO AMBIENTE` e sai como falha genérica (código 3),
    porque o `scripts/render.py` importa o playwright no topo. Sugestão: importar dentro da função que abre o
    navegador.

## Parte 2: a captura das telas

- **Como pedir uma captura:** copie `scripts/capturar-unnar/fichas/2026-11-30-telas-do-pedido.yaml`, ajuste as
  cenas e peça em `inbox/`. Quem roda é o escritório, porque o script precisa do Unnar rodando na máquina. O guia
  está em `scripts/capturar-unnar/README.md`.
- **Catálogo de cenas:** portal-agenda, portal-confirmar-presenca, portal-check-in, portal-check-out,
  portal-lancar-despesa (com `despesa: {descricao, valor}`), portal-sino, painel-presenca, painel-evento-aberto,
  painel-despesas, painel-sino.
- **Tamanhos:** celular em PNG 1170x2532 e em MP4 1080x1920 (a tela em 888x1920, com faixas de 96 px: o mesmo
  quadro das gravações antigas); painel em PNG 2880x1800. MP4 em H.264, 30 fps, sem áudio.
- **Manifesto** (`manifesto.yaml`), para cada arquivo:
  - a tela, o que aparece, as dimensões, os bytes e a duração;
  - os `momentos` do toque, para o `aos` dos destaques;
  - as `caixas` em pixels do próprio arquivo, já recortadas à parte que se vê (o que o `corte` e os `destaques` da
    ficha do gerador usam);
  - os `avisos`: as regras do `PROJETO.md` que o texto da tela toca em qualquer momento do vídeo.
- **Corte dos vídeos do celular:** o `corte_sugerido` é para `tela.formato: celular` (até 1417 px de altura). No
  `cartao`, use o `corte_sugerido_cartao` (até 865 px). Os dois cabem no Reel com o aviso "com dados de exemplo"
  abaixo da tela; conferimos cada um com a prévia do gerador.
- **Correspondência com a fila de pautas:**

  | Gravação antiga ou pauta | Tela nova |
  | --- | --- |
  | portal-01-agenda-duas-empresas | portal-agenda |
  | portal-02-confirmar-presenca | portal-confirmar-presenca |
  | portal-03-check-in | portal-check-in |
  | portal-04-lancar-despesa | portal-lancar-despesa ("Estacionamento na visita técnica", R$ 25,00) |
  | portal-05-aviso-de-escala-no-sino | portal-sino |
  | painel-08, presença no painel | painel-presenca.png ("Check-in feito", "Confirmado" e "Aguardando confirmação" na mesma equipe) |
  | painel-08, despesas no painel | painel-despesas.png |

- **Dados:** sem endereço, sem documento, sem telefone, sem dado real e sem senha no repositório. Os dados de
  demonstração e as credenciais ficam fora daqui, numa pasta privada do escritório. O script só roda contra o Unnar
  da própria máquina: se perceber qualquer coisa de fora, ou um endereço, telefone ou documento na tela, para a
  captura antes de gravar, e nada vai para `assets/`.
- **Peso:** esta rodada tem cerca de 6 MB (o PR inteiro, com as fontes, 7,5 MB). Cada nova rodada fica no histórico do repositório para sempre: peça só as cenas
  que as fichas vão usar.

# Divergências

1. **Horário no sino.** No dia, o aviso mostra "agora", "há 2 min" ou "há 3 h"; no dia seguinte, "ontem"; a data
   com a hora, só a partir do segundo dia. O horário exato do check-in aparece para o profissional, no portal
   ("Check-in 30/11/2026, 11:14"); no painel, a equipe mostra só a situação ("Check-in feito"). O `PROJETO.md` diz
   que "o horário aparece no aviso do sino": no dia, é "há X min". Sugestão: "data e hora ficam registradas", sem
   dizer que a empresa vê a hora no painel.
2. **Localização na tela.** O aviso "O navegador pode pedir sua localização. Compartilhar é opcional…" fica logo
   abaixo do botão "Fazer check-in". Aparece:
   - na confirmação, depois do toque (`portal-confirmar-presenca.png` e o vídeo a partir de 1,2 s);
   - no check-in, antes do toque (`portal-check-in-antes.png` e o primeiro segundo do vídeo);
   - na rolagem do vídeo da despesa (perto de 7 s).

   Os posts não falam de localização (regra `gps`). Sem o aviso: `portal-confirmar-presenca-antes.png`,
   `portal-check-in.png` e o vídeo do check-in com `inicio` a partir de 1,3 s. O manifesto marca `gps` nesses
   arquivos; como ele confere o texto da página inteira, o `portal-lancar-despesa.png` também sai marcado, com o
   aviso fora do quadro.
3. **Comprovante.** O formulário de despesa mostra "Nesta versão não há envio de comprovante — guarde o recibo com
   você." Bate com o `PROJETO.md`. Corte, se não quiser que apareça (marcado `comprovante`, inclusive no vídeo).
4. **"Endereço" como rótulo.** O sino do painel (`painel-sino.png`) mostra, atrás da lista, o atalho "Novo cliente:
   Contato, documento e endereço". É o nome dos campos, não um endereço. Corte, se o post não puder citar a palavra.
5. **Rolagem no vídeo da despesa.** Depois do envio, entre cerca de 6,3 s e 7,6 s, o `portal-lancar-despesa.mp4`
   rola pela página do evento: passam o aviso de localização, o link "Abrir no mapa", o cliente com o telefone falso
   (00) 00000-0000 e o cachê da profissional. Para o Reel, use o trecho até 6 s (o formulário) ou a partir de 7,6 s
   (`momentos.na-lista`).
6. **Endereço numa tela antiga.** O exemplo `gerador/exemplos/carrossel-conheca-o-unnar.yaml` (slide 4) e a arte 4
   do post 02 do lote 1 usam `assets/capturas-do-site/unnar-portal-celular.png`, que mostra no cartão do casamento o
   local com rua, número e cidade. O `PROJETO.md` diz para não mostrar endereços. A `portal-agenda.png` nova mostra
   só o nome do local.
7. **Pastas do escritório.** O `ESCRITORIO.md` lista só `assets/`, `scripts/` e `tools/` como pastas em que o
   escritório cria arquivos; este PR mexe em `gerador/` porque o pedido mandou. Sugerimos incluir `gerador/` no
   `ESCRITORIO.md`.
8. **README da raiz.** Não cita o `gerador/` e fala de `CHROME_PATH` só para os scripts antigos.
9. **Para conferir aí:** rodamos o gerador alterado só no Windows (e a parte sem navegador num Linux com Python
   3.13, onde o `requirements.txt` instalou). Confirme que no seu ambiente ele acha o Chrome sozinho, não injeta
   fonte (Inter e Gelasio já instaladas) e sai igual. Diga também se o gerador roda como root, para decidirmos o
   `--no-sandbox` (item 3 das sugestões).

Entre os Reels 2 e 3 versionados e as fichas atuais: nenhuma divergência.
