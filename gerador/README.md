# Gerador de posts e Reels

A ideia vira uma **ficha YAML** curta e o código monta a peça no padrão aprovado: slides PNG
1080x1350 ou Reels MP4 1080x1920 com trilha. Ninguém escreve nem corrige HTML à mão. Isso
economiza tokens e mantém tudo igual entre as semanas.

```bash
python3 -m gerador <ficha.yaml> --previa   # só a prévia e as checagens (segundos)
python3 -m gerador <ficha.yaml>            # peça final (Reel de 15 s: cerca de 2 min)
python3 -m gerador <ficha.yaml> --saida /tmp/teste/reel   # grava em outro lugar, sem mexer na peça aprovada
```

Rode na raiz do repositório. No Windows, `python` (ou `py`) no lugar de `python3`.

Requisitos:
- Python 3.10 ou mais novo: `pip install -r gerador/requirements.txt` (de preferência num
  ambiente virtual fora do repositório; o arquivo traz as versões testadas).
- Google Chrome. O gerador procura no lugar padrão do Linux (`/usr/bin/google-chrome`), do
  macOS e do Windows (`Program Files`); em outro lugar, defina `CHROME_PATH`. Sem Chrome, ele
  usa o Chromium do Playwright (`playwright install chromium`), que não toca o MP4 H.264 das
  telas: o Reel com vídeo sai com `arquivo não carregou`.
- `ffmpeg` (só na peça final de Reel): o do `PATH` ou o caminho em `FFMPEG`.
- Fontes: Inter e Gelasio do sistema, se instaladas; se não, o gerador usa as de `assets/fonts`
  (Inter 3.19 e Gelasio 1.008, licença OFL) e avisa no stderr. A Sora vem sempre de `assets/fonts`.

## Como usar para gastar pouco
1. Escreva a ficha copiando um exemplo (`reels/2026-12/*.yaml` ou `gerador/exemplos/`).
2. Rode com `--previa`. Leia a saída: `OK` ou a lista de `REGRA` e `PROBLEMA`.
3. Olhe **só** a imagem `*-previa.jpg` (uma folha pequena com 5 quadros ou todos os slides),
   nunca o HTML gerado nem quadro por quadro.
4. Corrija a ficha, não o HTML. Quando sair `OK`, rode sem `--previa`.

A saída termina com `OK` (código 0) ou `REVISAR` (código 1). Ficha mal preenchida dá
`ERRO NA FICHA` (código 2). Falta de Chrome ou de ffmpeg dá `ERRO NO AMBIENTE` e outra falha
dá `ERRO` (código 3): nesses dois casos a peça não foi gerada.

`saida` (na ficha ou em `--saida`) é relativa à raiz do repositório. No Windows, `/tmp/...`
vai para a pasta temporária do sistema. No carrossel, `saida` é uma pasta. No Reel, é o nome do
arquivo **sem extensão**: `--saida /tmp/teste/reel` gera `reel.html`, `reel.mp4` e
`reel-previa.jpg` em `/tmp/teste/` (uma barra no fim ou um ponto no nome mudam o resultado).

Testes rápidos, sem navegador nem ffmpeg (na raiz do repositório):
`python -B -m unittest discover -s gerador/testes`.

## Reels de cena (`tipo: reel-conversa`, `reel-pasta` e `reel-bloqueio`)
Cada cenário é um tipo; eles se revezam (veja `pautas/fila.md`). Exemplos: `reels/2027-01/*.yaml`. Os
tempos, o teclado, o cursor e os sons saem sozinhos. Comum a todos:
- `gancho`: até 2 linhas (`\n`), inteiro no primeiro quadro; com `?` sai REVISAR;
- `fecho`: a cena da solução (`gerador/solucao.py`), sempre em fundo claro e separada do problema: `titulo` (até 2
  linhas), `tela: {arquivo, corte}` e `passos`, uma lista de `{texto, area, enquadra, tela}` (frase, o que
  destacar, onde a câmera para em pixels da imagem e, se mudar, outra imagem). Um ou dois passos;
- alvo de 12 a 18 s (acima de 22 s sai REVISAR).

**Conversa:** `conversa: {nome, sub, foto, grupo}` e `mensagens`, na ordem. Cada item é um destes:
`{eu: ...}` (digitada no teclado), `{de: Bia, texto: ...}` ou `{de: Bia, audio: "4:47"}`,
`{aviso: ...}` (com `participantes`), `{banner: {de, texto, foto}}` (notificação no topo) e
`{rascunho: ...}` (digitada e não enviada). Opcionais: `hora` (entre aspas), `pausa` (segundos), `foto` e
`antes: true` (já está na tela). Fotos: `festa`, `por-do-sol`, `caixa-de-som`, `sem-foto`, `flor`, `praia`, `camera`.

**Pasta:** a tela de um notebook filmada com o celular (mão, reflexo, grão e teclado saem sozinhos).
`pasta` (nome da pasta), `dia` (data no relógio), `arquivos` (4 a 10 itens `{nome, quando: "08/01/2027 17:05"}`;
os últimos, com `digita: true`, são copiados e renomeados na hora), `aviso: {titulo, texto, botoes}` e
`toast: {de, texto, foto}`, a mensagem que chega no canto. No fim o notebook
fecha e entra a solução. Só ícones genéricos: nada de logo de sistema, navegador ou planilha de verdade.

**Bloqueio:** um celular filmado no criado-mudo, vibrando a cada aviso. `dia`, `hora` (entre aspas), `bateria`,
`notificacoes` (3 a 10 itens `{de, texto, hora, foto, tipo: mensagem|chamada, antes, pausa}`, a mais nova por
último) e `alerta: {titulo, texto, botao}`. No fim a pessoa vira o celular para baixo.

Na conversa, a pessoa bloqueia o celular antes da solução.

Cenário novo: um módulo com `montar` e um modelo em `modelos/` com `ready()`, `seek(t)` e os marcadores de `solucao.py`; a prévia, as
checagens, o vídeo e os sons vêm de `reel_conversa.gravar`.

## Reels "Mesa de controle" (`tipo: reel-mesa`)

```yaml
tipo: reel-mesa
saida: reels/2026-12/reel-03-escala        # opcional; padrão: mesmo nome da ficha
gancho: "Quem trabalha no *sábado*?"        # primeira frase, aparece no quadro 1
pecas:                                      # até 4 encaixes, na ordem 1 a 4
  - {nome: Escala, icone: calendario, frase: "Monte a *escala* do evento"}   # estado padrão: cai
  - {nome: Confirmação, icone: confirmado, estado: encaixada}               # já aparece no lugar
  - {nome: Check-in, icone: checkin, estado: vazia}                         # encaixe vazio
tela:
  arquivo: assets/unnar/gravacoes/portal-05-aviso-de-escala-no-sino.mp4    # PNG ou MP4
  formato: cartao              # vídeo: celular (padrão) ou cartao; imagem: sempre cartão
  corte: [120, 330, 840, 735]  # vídeo: x, y, largura, altura na tela original
  inicio: 0.9                  # vídeo: segundo em que o trecho começa
  console: assets/...png       # opcional: imagem pequena na tela do console
  frases: ["a equipe vê no *sino*", "e recebe por *e-mail*"]     # 2,3 s cada
  destaques:                   # em pixels da imagem ou do vídeo original
    - {x: 150, y: 465, w: 780, h: 150, raio: 24, aos: 1.1}       # aos = segundos depois da tela aparecer
  rotulo: Tela real do Unnar   # opcional
  nota: "Tela real do Unnar, com dados de exemplo."   # opcional; aviso sob a tela (padrão)
fecho: {linha1: "Gerencie menos.", linha2: "*Crie mais.*", botao: "Conheça o Unnar · link na bio"}  # opcional
legenda: |                     # texto do post (passa pelas regras também)
  ...
regras_aceitas: []             # nomes de regras aceitas de propósito (ver abaixo)
```

- `*palavra*` é a palavra-chave da frase: Gelasio itálico dourado, na caixa de seleção. Uma
  por frase. A pontuação colada nela (`*sábado*?`) fica fora do destaque.
- Ícones: `calendario`, `confirmado`, `checkin`, `despesa`, `sino`, `equipe`, `painel`,
  `agenda`, `camera`.
- Os tempos saem sozinhos: gancho de 2,4 a 3 s, 2 s por peça que cai, 2,3 s por frase da
  tela e 2,7 s de fechamento. A câmera, as etiquetas, as faíscas e a trilha seguem os tempos.
- Para a série de quarta: as peças das semanas anteriores entram com `estado: encaixada`.
- O vídeo pode ter qualquer tamanho (portal 1080x1920, painel 1920x1080): o gerador lê o
  tamanho do MP4, e `corte` e `destaques` são em pixels do vídeo original. Sem `corte`, vale o
  dos vídeos do portal, `[120, 330, 840, 1208]`, que esconde o cabeçalho deles (nas gravações
  de 26/11, com a logo antiga); para outro tamanho, informe o `corte`. Se aparecer endereço,
  corte menos altura (como no Reel 3).

## Carrosséis (`tipo: carrossel`)

```yaml
tipo: carrossel
marca: u                      # u = Unnar (Gelasio e dourado), v = Vorinn (Sora e azul)
saida: posts/2026-12/10-escala
slides:
  - selo: Para empresas de eventos e fotografia
    titulo: "Gerencie menos.\n*Crie mais.*"     # 1º slide vira h1; os outros, h2
    texto: Conheça o Unnar.
    tela: {arquivo: assets/capturas-do-site/unnar-painel-conteudo.png, formato: capa}
  - selo: Como funciona
    titulo: Clientes, eventos e equipe *num só lugar*.
    lado_a_lado: true
    cartoes:
      - {selo: Painel, titulo: "No computador, para a gestão", texto: "Clientes, eventos e equipe."}
      - {selo: Portal, titulo: "No celular, para a equipe", texto: "Agenda e check-in."}
legenda: |
  ...
```

`tema` (só com `marca: u`): `escuro` ou `claro`, os dois com letra grande; revezam de um carrossel para o outro. Sem o campo, sai a letra menor dos posts antigos.

Blocos de um slide, na ordem em que aparecem: `checklist` (itens com caixinha; `[x] ` na frente marca, risca e mostra a barra;
acima de 6 itens a letra diminui), `selo`, `titulo` (ou `h1`/`h2`), `texto`
(texto ou lista de parágrafos; `**negrito**`), `grande`, `lista` (itens com `titulo` e
`texto`, ou só frases), `cartoes` (com `lado_a_lado: true` ficam em 2 colunas), `passos`,
`tela` (`capa`, `larga`, `corte` ou `celular`, que põe o texto ao lado; `nota` opcional),
`cta` (`botao`, `sub`), `nota`, `monograma` (Vorinn, capa).

**Cuidado com o YAML:** dentro de `{ }` a vírgula separa campos. Texto com vírgula ou com
dois-pontos vai entre aspas.

Saída: `01.png`, `02.png`... + `legenda.md` + `previa.jpg` na pasta `saida`. Com `--previa`,
só a `previa.jpg` (os slides vão para uma pasta temporária).

## Checagens automáticas
- **Layout:** legenda em mais de 2 linhas ou abaixo da área segura; etiqueta ou tela real
  fora do quadro; texto do slide passando da margem ou encostando no rodapé.
- **Arquivos e fontes:** imagem ou vídeo que não carregou; fonte que não está instalada.
- **Regras do PROJETO.md** (em todo texto da ficha, legenda incluída). Para aceitar uma de
  propósito, ponha o nome em `regras_aceitas`:
  `tempo-real`, `gps`, `prova-presenca`, `comprovante`, `reembolso`, `aprovacao-despesa`,
  `notificacao`, `app-de-loja`, `teste-gratis`, `orcamento`, `gravacao`, `endereco`,
  `gancho-proibido`, `banco-proprio`. Se o PROJETO.md mudar, atualize a lista em `gerador/comum.py`.

As checagens não substituem o olho: a prévia ainda é conferida antes de pedir o "aprovo".

## Publicação
Depois do merge, o Buffer recebe o link raw fixado no commit:
`https://raw.githubusercontent.com/Machado-code/vorinn-social/<sha>/<caminho>`.

## Divisão do trabalho
- **Claude (claude.ai e tarefa de domingo):** escreve as fichas a partir da fila de pautas,
  roda o gerador, confere a prévia e manda para o "aprovo".
- **Escritório:** revisa e testa o código e cuida do que depende do Unnar rodando, como
  capturar telas e trechos reais por script com dados de demonstração (pedido em `inbox/`).
- **Matheus:** aprova as peças e os merges.

## Próximos passos
- Captura automática de telas do Unnar local (escritório).
- Novos tipos quando forem aprovados: Reel de tela gravada (o formato do Reel 1) e stories.
