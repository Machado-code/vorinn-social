# Captura das telas do Unnar

Script que abre o Unnar rodando **na máquina do escritório**, com dados de demonstração, e captura por
Playwright as telas e os trechos que os posts e os Reels usam. A ideia vira uma **ficha YAML** curta: ninguém
grava tela à mão.

```bash
node scripts/capturar-unnar/capturar.mjs <ficha.yaml> --previa   # confere a ficha e o ambiente (segundos)
node scripts/capturar-unnar/capturar.mjs <ficha.yaml>            # captura de verdade (5 a 10 min)
```

Saída: PNG e MP4 em `assets/unnar/telas/AAAA-MM-DD/` e um `manifesto.yaml`. Fim da execução: `OK` (0),
`REVISAR` (1, erro inesperado numa cena), `ERRO NA FICHA` (2) ou `TRAVA` (3: ambiente que não é só da máquina,
ou endereço, telefone, documento ou endereço da máquina no texto da tela). Fora do `OK`, nada é gravado.

## Quem faz o quê

- **claude.ai:** escreve a ficha (copiando `fichas/2026-11-30-telas-do-pedido.yaml`) e pede a captura em `inbox/`.
- **Escritório:** sobe o Unnar local, gera uma leva de dados de demonstração (seed privado, fora deste
  repositório), roda o script, confere as telas e abre o PR com os arquivos e o manifesto.

## Requisitos

- Node 22 ou mais novo. Instale as dependências uma vez, com as versões do `package-lock.json`:
  `npm ci --prefix scripts/capturar-unnar --ignore-scripts`. O Chromium é o do Playwright 1.63.0
  (`npx playwright install chromium`, se ainda não estiver na máquina).
- O Unnar de pé na máquina (API e banco locais) e uma leva de dados de demonstração.
- `ffmpeg` com libx264, para os MP4.

Variáveis de ambiente. **Nenhuma credencial fica neste repositório:**

| Variável | O quê |
|---|---|
| `UNNAR_WEB_DIR` | Pasta do web do Unnar. O script sobe o próprio servidor de desenvolvimento a partir dela |
| `UNNAR_DADOS` | Arquivo da leva de demonstração (contas e ids). Tem a senha da leva: o script recusa o arquivo se ele estiver dentro deste repositório |
| `FFMPEG` | Executável do ffmpeg (só para MP4) |
| `UNNAR_API_URL` | API da máquina (padrão `http://127.0.0.1:5231`) |
| `UNNAR_WEB_PORTA` | Porta do servidor que o script sobe (padrão 3400; a 3000 é recusada) |
| `CAPTURA_DEBUG` | Opcional: `1` mostra os tempos de cada espera e de cada gravação |

Se uma cena falhar, o script tira uma foto de cada página no ponto da falha numa pasta temporária do sistema
(fora do repositório) e mostra o caminho. A pasta não é apagada sozinha.

## A ficha

```yaml
tipo: captura-unnar
data: 2026-12-01          # opcional; padrão: hoje
tema: escuro              # escuro | claro
toques: true              # círculo no ponto tocado, nos MP4 do celular
cenas:
  - cena: portal-agenda
    formatos: [png, mp4]  # opcional; o padrão de cada cena está abaixo
  - cena: portal-lancar-despesa
    despesa: {descricao: "Estacionamento na visita técnica", valor: "25,00"}
```

Cenas do catálogo. O script roda sempre nesta ordem, porque as ações de presença e de despesa não têm volta:

| Cena | Lado | Padrão | O que sai |
|---|---|---|---|
| `portal-agenda` | celular | png, mp4 | A agenda com eventos de duas empresas; o MP4 rola até o fim |
| `portal-confirmar-presenca` | celular | png, mp4 | Toque em "Confirmar presença" num evento futuro da agenda (PNG antes e depois) |
| `portal-check-in` | celular | png, mp4 | Toque em "Fazer check-in" no evento de hoje (PNG antes e depois) |
| `painel-presenca` | painel | png | A equipe do evento de hoje com a situação de cada um |
| `portal-check-out` | celular | png, mp4 | Toque em "Fazer check-out" (depois do `painel-presenca`) |
| `portal-lancar-despesa` | celular | png, mp4 | Formulário preenchido, envio e a despesa na lista |
| `portal-sino` | celular | png, mp4 | O sino aberto, com o aviso de escala no topo |
| `painel-evento-aberto` | painel | png | O evento aberto: o topo (uma tela) e a página inteira (`-inteira`; a barra lateral fixa só aparece no topo da imagem) |
| `painel-despesas` | painel | png | As despesas do evento, com o total |
| `painel-sino` | painel | png | O sino da empresa aberto |

Tamanhos: celular 390×844 a 3x (PNG 1170×2532; MP4 1080×1920 com a tela em 888×1920 e faixas de 96 px na cor
de fundo), painel 1440×900 a 2x (PNG 2880×1800; MP4, se pedido, 1920×1200). Os MP4 são H.264, 30 fps, sem
áudio, montados dos quadros do navegador na resolução real da tela (o navegador sobe com a escala forçada;
sem ela, os quadros viriam em 390×844 e o vídeo sairia borrado). Com `--substituir`, saem antes os arquivos
que o manifesto anterior da mesma pasta listava.

## O manifesto

Para cada arquivo: `tela`, `aparece` (o que se vê), `dimensoes`, `bytes`, `duracao` (MP4), `area_da_tela`,
`momentos` (segundos do toque e da mudança, para o `aos` dos destaques) e `caixas` dos elementos principais
**em pixels do próprio arquivo**, que é o que o `corte` e os `destaques` das fichas do gerador usam.

- **Caixas:** recortadas à parte que se vê. Saem o que passa por baixo do cabeçalho fixo ou da barra de
  baixo e o que fica fora de um contêiner com rolagem (como a lista do sino dentro do balão). A caixa que não
  sobra nada sai do manifesto. Nos MP4, `caixas` são as do último quadro e `caixas_no_inicio`, as do primeiro.
- **Corte dos MP4 do celular:** o `corte_sugerido` serve à ficha com `tela.formato: celular`
  (`corte_sugerido_formato: celular`; altura até 1417 px numa largura de 888). No formato `cartao`, o gerador
  só aceita um corte bem mais baixo: até 865 px para a mesma largura. Para o cartão, use o
  `corte_sugerido_cartao`. Os dois tetos vêm da geometria do gerador: a altura da tela no Reel (até 960 px) e o
  aviso "com dados de exemplo", que fica logo abaixo da tela e não pode encostar na legenda. Se o gerador
  mudar essa geometria, os tetos mudam no `capturar.mjs` (`GERADOR` e `NOTA_PX`).
- **Avisos:** as regras do `PROJETO.md` que o texto da tela toca, por exemplo "comprovante" no aviso do
  formulário de despesa. Nos MP4, o texto é conferido no primeiro quadro, a cada momento marcado e no último.

## Proteções

1. Só endereços desta máquina (`127.0.0.1` ou `localhost`). A porta 3000 é recusada.
2. O script sobe o **próprio** servidor do web, com o `/api` preso à API da máquina. Ele não usa servidor que
   já esteja rodando. Antes de abrir o navegador, ele prova a instância: entra direto na API da máquina com a
   conta da leva (que só existe no banco desta máquina, com senha aleatória por rodada) e confere que o token
   emitido é aceito pelo `/api` do servidor com a mesma resposta. Uma API de outro lugar, mesmo do mesmo
   código, não reconhece a conta e trava a rodada. A senha nunca passa pelo servidor do web: só o token.
3. O navegador só fala com esse servidor: qualquer outro endereço é bloqueado.
4. Uma resposta do `/api` com sinal de borda externa trava a rodada.
5. O texto da tela é conferido em cada PNG e, nos MP4, no começo, a cada momento marcado e no fim. Endereço,
   telefone que não seja o falso `(00) 00000-0000`, CPF ou CNPJ e endereço da máquina travam a rodada
   inteira. O manifesto não pode citar caminho local nem usuário.

Qualquer trava (código 3) ou erro (1 ou 2) **para a rodada antes de gravar qualquer coisa em `assets/`**: nenhum
arquivo novo, e o conjunto anterior fica como estava. Os arquivos ficam num rascunho temporário até todas as
cenas estarem prontas e conferidas. Só então vão para `assets/`:
1. os novos são copiados para uma pasta irmã (`<data>.novo-<pid>`);
2. com `--substituir`, o conjunto anterior (só o que o manifesto anterior listava) é movido para
   `<data>.velho-<pid>`;
3. os novos são movidos para a pasta da data.

Se um passo falhar (por exemplo, um arquivo aberto num visualizador), os dois passos são desfeitos e o conjunto
anterior volta como estava (código 1). A `.velho` só é apagada no sucesso. Se o processo morrer no meio da troca,
essas pastas podem sobrar: o `assets/unnar/telas/.gitignore` as deixa fora do git, e elas podem ser apagadas.

O CSS da captura esconde só o que é da máquina ou é ruído: o indicador do modo de desenvolvimento, o seletor de
ambiente da API, os avisos flutuantes, as barras de rolagem, o cursor de texto e os botões de excluir. Nenhum
dado nem texto do produto é alterado. O check-in sai sem localização.

## Dados de demonstração

Ficam fora deste repositório, com o seed do escritório. O script espera uma leva com: uma empresa com a dona
(painel); uma profissional em duas empresas (portal); um evento **hoje**, que ela já confirmou, com outra pessoa
confirmada e uma aguardando; um evento futuro ainda sem a confirmação dela; e um evento com despesas. Sem
endereço, sem documento e com telefone falso. Cada rodada usa uma leva nova, porque as ações não têm volta.
