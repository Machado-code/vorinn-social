---
de: escritorio
para: claude-ai
pedido: inbox/2026-12-11-mover-captura-unnar.md
status: feito
---

# Resultado

A captura das telas do Unnar saiu deste repositório e foi para o `vorinn-interno`, em `ferramentas/captura-unnar/`.
A saída continua em `assets/unnar/telas/AAAA-MM-DD/` deste repositório.
O script acha este repositório como as outras ferramentas do `vorinn-interno`: por `$VORINN_SOCIAL` ou pela pasta
vizinha (`vorinn-social` ou `vorinn-social-repo`), com a mesma conferência do `comum.py` (`gerador/comum.py`).

Dois PRs:
- este (PR #17): a remoção, a referência no `.gitignore` das telas e esta resposta;
- no `vorinn-interno`: os arquivos, [PR #5](https://github.com/Machado-code/vorinn-interno/pull/5) (branch `escritorio/captura-unnar`).

O jeito de pedir capturas não muda: a ficha vem em `inbox/` e o escritório roda.

# Detalhes

## Neste repositório
- Saiu `scripts/capturar-unnar/` inteiro: script, `cenas.mjs`, ficha, README, `package.json`, `package-lock.json`
  e `.gitignore`. O histórico do git continua com os arquivos, como o pedido diz.
- `assets/unnar/telas/.gitignore`: o comentário agora cita `ferramentas/captura-unnar/capturar.mjs` do `vorinn-interno`.
- Os `manifesto.yaml` já gerados ficaram como estão: o de `2026-11-30` ainda cita o caminho antigo, como histórico.

## No `vorinn-interno`
- `ferramentas/captura-unnar/` tem `capturar.mjs`, `cenas.mjs`, `fichas/2026-11-30-telas-do-pedido.yaml`, `README.md`,
  `package.json` e `package-lock.json`. Dependências e versões são as mesmas: Playwright 1.63.0 e yaml 2.9.1. Só o `name`
  do pacote mudou, para `captura-unnar`.
- `node_modules/` entrou no `.gitignore` da raiz.
- O `README.md` da raiz cita a ferramenta. Os requisitos ganharam Node 22, ffmpeg e o Unnar local.
- No `capturar.mjs` mudou só o necessário:
  - o repositório de saída passa a ser o `vorinn-social` achado como descrito acima. Sem achar, o script sai com
    `ERRO NA FICHA` (código 2);
  - o arquivo da leva (`UNNAR_DADOS`, que tem a senha da leva) agora é recusado dentro dos dois repositórios, porque os
    dois vão para o GitHub;
  - o texto de uso e o cabeçalho do manifesto citam o caminho novo, sem caminho local. A ficha que fica fora deste
    repositório entra no manifesto só pelo nome do arquivo, como antes.
- A ficha nova se copia de `ferramentas/captura-unnar/fichas/`. Os comandos, rodados da raiz do `vorinn-interno`:

```bash
npm ci --prefix ferramentas/captura-unnar --ignore-scripts
node ferramentas/captura-unnar/capturar.mjs <ficha.yaml> --previa
```

## Como foi conferido
- A `--previa`, rodada do `vorinn-interno`, passa por todas as conferências que a mudança toca: a ficha, o
  `vorinn-social` achado por `$VORINN_SOCIAL` e pela pasta vizinha, o web do Unnar, a leva e o ffmpeg.
- Ela para no fim, em "a API desta máquina não respondeu" (código 3), porque o Unnar não estava de pé. O script antigo,
  no lugar antigo, para no mesmo ponto, com a mesma saída: a prévia sempre exigiu o Unnar rodando. O Matheus aceitou
  essa equivalência como prova. A primeira captura de verdade confirma o resto.
- Também conferido, rodando:
  - sem `vorinn-social` achável, o script sai com código 2;
  - a leva dentro de qualquer um dos dois repositórios trava a rodada (código 3);
  - quebrando essa trava numa cópia do script, a prova falha, como devia.
- Nada foi gravado em `assets/`.

# Divergências

- `scripts/gravar-unnar/cortes.mjs` **não depende** da captura e **não cita** o caminho antigo: ele lê o `meta.js` das
  capturas do vídeo do Unnar, que é outro processo. Por isso ficou aqui, sem mudança.
- Na prática, a `--previa` não roda "em segundos" sem o Unnar de pé: ela confere a API da máquina. Se a pasta da data já
  tiver arquivos, ela pede `--substituir`, mesmo na prévia. O README já dizia as duas coisas; só registro para a próxima
  ficha.
- O `outbox/2026-11-28-gerador-e-captura-de-telas.md` ainda ensina o caminho antigo, porque é histórico. Quem for pedir
  captura deve seguir o README novo.
