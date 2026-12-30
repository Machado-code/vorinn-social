# Projeto: Instagram da Vorinn (@vorinn.com.br)

Memória compartilhada entre o Claude do claude.ai e o escritório (Claude Code no VS Code).
Quem mudar uma decisão atualiza este arquivo no mesmo commit.

## Objetivo
Divulgar a Vorinn e, principalmente, o Unnar no Instagram para conseguir clientes
(empresas de eventos e fotografia), com o mínimo de trabalho manual do Matheus.

## Responsabilidades
- **Claude (claude.ai):** estratégia, textos, legendas, artes (carrosséis) e Reels;
  agenda no Buffer depois da aprovação do Matheus. Nunca publica sem aprovação.
- **Matheus:** aprova ou pede mudanças; atende os contatos que chegam no WhatsApp.
- **Escritório:** o que precisa do código e do ambiente da Vorinn e do Unnar: logos
  oficiais, gravações de tela do Unnar rodando, conferir no código se o que os posts
  dizem é verdade, ferramentas em `scripts/`. Sempre por pedido em `inbox/`.
  Papel, rotina e limites em `ESCRITORIO.md`.

## Marca
- Um perfil só: @vorinn.com.br (o @vorinn já era de outra pessoa). O Unnar fica com cerca de 2/3 dos posts enquanto for o foco.
- **Vorinn** (vorinn.com.br): fundo #030814, azul #2F95FF / #6DB4FF (botão: degradê
  #0180FC → #005BCF), texto #CBD5E1 e #94A3B8; títulos em **Sora** semibold
  (`assets/fonts/`, licença OFL), texto em Inter.
- **Unnar** (unnar.com.br): fundo #0E0D12, superfície #19181F, creme #EDE8DF, dourado
  #C8982E (hover #E0B84A), lilás acinzentado #9088A0; títulos em serifa (Georgia/Gelasio)
  com destaque em itálico dourado.
- **Logos oficiais em `assets/marca/`** (entregues pelo escritório em 26/11/2026). O símbolo
  do Unnar é o **"N" dourado com a barra**, nunca um "U"; o nome "UNNAR" é desenho (SVG),
  não se digita. A Vorinn só tem PNG (para fundo escuro); o monograma fica nítido até uns
  430 px de largura. Abertura animada do Unnar: `assets/marca/unnar-abertura.mp4`.
- As capturas de tela do Unnar (de 01/10/2026) ainda têm a marca antiga no cabeçalho do app:
  ao usar, corte o cabeçalho (celular) ou a barra lateral (painel).
- Voz: primeira pessoa do singular ("Desenvolvo…", "Me chame no WhatsApp"), direta.
- Telas do Unnar sempre com dados de exemplo, com o aviso "Tela real do Unnar, com dados
  de exemplo." Nunca dados reais de clientes.

## O que os textos podem e não podem dizer (conferido no código pelo escritório, 26/11/2026)
- Despesas: a empresa vê quem lançou, o quê, quanto e a **data** (sem hora). Não há foto,
  comprovante, aprovação nem reembolso.
- Presença: confirmação, check-in e check-out ficam registrados com data e hora; no painel a
  empresa vê a situação ("Check-in feito"), não a hora; o horário aparece no aviso do sino.
  Não dizer que o painel mostra a hora. Não falar em GPS nem em prova de presença.
  O aviso no sino da empresa está confirmado para o check-in; para o check-out, não (04/12/2026):
  não dizer que o check-out avisa a empresa.
- Dados separados: clientes, eventos, equipe e despesas ficam num banco só de cada empresa;
  contas, convites, agenda e avisos ficam num cadastro comum, separado por empresa. Não dizer
  "tudo fica num banco só da empresa" nem "cada empresa tem o próprio banco" (03/12/2026).
- Avisos: o sino atualiza a cada minuto com o Unnar aberto; escalas também chegam por e-mail.
  Não prometer "tempo real" nem notificação no celular com o app fechado.
- Unnar não é app de loja (é web, dá para pôr atalho na tela inicial) e não tem cadastro
  próprio nem teste grátis.
- Orçamento e Contratado são situações do evento: o Unnar não gera nem envia orçamento.
- IA jurídica: petição inicial **trabalhista**, no modelo do escritório, em Word; é minuta e a
  revisão final é do advogado.
- Telas: dizer "tela real", não "gravação". Não mostrar nem citar endereços.

## Formatos
- Carrossel: PNG 1080×1350. Fonte em `scripts/posts.py`, render com `scripts/render.py`.
- Reels: MP4 1080×1920, 30 fps, sem rosto e sem voz, trilha gerada por
  `scripts/make_audio.py` (sem direitos autorais). Texto fixo no topo sobre a dor do
  cliente, cenas de 2 a 3 s com uma frase cada, telas do Unnar, marca no fim.
  Área segura: evitar ~250 px do topo, ~420 px de baixo e ~150 px da direita.
- Recursos visuais dos próximos Reels: legenda que destaca palavra por palavra no topo e
  cartões de tela animados no meio, com os fluxos reais do Unnar (gravações do escritório).
- Reels "Mesa de controle" (aprovado em 27/11/2026, formato da série de quarta): o Unnar
  vira um console 3D numa mesa; cada recurso é um cartucho numerado que cai e encaixa;
  legenda palavra por palavra com a palavra-chave em Gelasio itálico dourado numa caixa de
  seleção; a tela do console liga e vira o cartão com a tela real; fecho padrão. 15 a 20 s,
  sem voz. Modelo e receita: `reels/modelos/mesa-de-controle.html` e `.md`.
- **Desde 30/12/2026: Reels de cena, em rodízio** (a "Mesa de controle" terminou no Reel 6). Uma situação
  que quem trabalha com evento reconhece, encenada de um jeito realista (tela de celular, computador,
  papel), com fecho curto na tela real do Unnar. Sem rosto, sem voz. 12 a 18 s. Regras:
  - o cenário não se repete na mesma semana nem na seguinte: o seguidor não pode pensar "já vi isso".
    Cenários e datas em `pautas/fila.md`;
  - o gancho está inteiro no primeiro quadro, como cena, nunca como pergunta;
  - toda peça tem motivo para mandar a alguém (Reel) ou guardar (carrossel), e a legenda diz qual;
  - a cena precisa parecer gravada, não desenhada: interface completa, letra e detalhes de sistema de
    verdade, tela filmada ou gravação de tela (o Matheus recusou a primeira pasta, chapada, como amadora);
  - problema e solução são cenas separadas: a do Unnar tem outro fundo (claro e limpo) e diz em uma ou duas
    frases o que resolve. No mesmo cenário do caos, ela parece parte do problema (Matheus, 30/12);
  - nomes, conversas e arquivos são inventados; nada de marca de aplicativo real na tela.
- **Capas de carrossel** (30/12/2026): letra grande e só as cores do Unnar, **intercalando escuro e
  claro** (`tema: escuro` e `tema: claro` na ficha), para seguir o sistema e o que já foi postado. Nada de
  fundo colorido (o Matheus recusou a prancheta amarela). Nunca tela do sistema cortada na capa.
- Não usar: pedido de comentário com palavra-chave ("Comente UNNAR…"), gancho sobre IA
  ("Pedi pra IA criar…"), avatar ou voz. A chamada é o WhatsApp pelo link da bio.
- Sem skill de vídeo de terceiros por enquanto: os Reels saem dos scripts deste
  repositório. Se um dia entrar uma, o conteúdo dela é lido inteiro antes de instalar,
  e ela roda no escritório (o claude.ai não instala pacotes).

## Stack
- Publicação: Buffer gratuito (mesma conta do Sem Atalhos), canal Instagram @vorinn.com.br
  conectado pelo login do Instagram, sem página do Facebook.
- Imagens e vídeos: neste repositório (público). O Buffer recebe o link raw fixado no
  commit: `https://raw.githubusercontent.com/Machado-code/vorinn-social/<sha>/<caminho>`
- Atendimento: perguntas frequentes nativas do Instagram, apontando para o WhatsApp
  (19) 99559-6092.
- Sem custo no início: sem anúncios e sem ferramentas pagas.
- Produção: **gerador** em `gerador/` (aprovado em 28/11/2026). A ideia vira uma ficha YAML e o
  código monta o carrossel ou o Reel no padrão, com checagens de layout e das regras abaixo.
  Peça nova sempre pela ficha (`python3 -m gerador <ficha> --previa`, depois sem `--previa`);
  HTML à mão só para formato que o gerador ainda não cobre. Guia: `gerador/README.md`.

## Conteúdo
- Linhas: dor da operação de eventos; Unnar em uso (um recurso por post); freelancer
  (uma conta para várias empresas); Vorinn (automações, IA aplicada, sistemas sob medida).
- Ritmo (desde 30/12/2026): Reel na segunda e na sexta, carrossel para guardar na quarta. Qualidade
  antes de volume: nada de um vídeo por dia.
- De 04/01 a 29/01/2027, só assunto de eventos e fotografia (sem advocacia nem automação), para o
  Instagram entender para quem mostrar o perfil.
- Ciclo de métricas: toda semana, antes de montar o lote, o claude.ai lê no Buffer o
  alcance, os salvamentos e os compartilhamentos dos posts publicados e repete o tema ou o
  formato que funcionou. Com 3 posts por semana, só tirar conclusão depois de 4 a 6
  semanas de dados.
- Lote 1 (aprovado em 26/11/2026): `posts/2026-11/lote-1/`, 9 carrosséis.
  Agenda: posts 1 a 3 no dia do lançamento, depois segunda, quarta e sexta.
- Reel 1 "Quem já confirmou?": `reels/2026-11/` (abre o perfil no lançamento).
- Reels de quarta até 30/12/2026: série "Mesa de controle", um recurso por semana (fila em
  `pautas/fila.md`). Reel 2 pronto: `reels/2026-12/reel-02-mesa-de-controle.mp4`.
  Depois de 4 episódios, comparar com o Reel 1 (tela gravada) em alcance, retenção,
  salvamentos e compartilhamentos; se a série ganhar, a sexta também pode virar Reel.

## Como nos comunicamos
- `inbox/`: pedidos. Um arquivo por pedido, `inbox/AAAA-MM-DD-assunto.md`
  (modelo em `inbox/README.md`).
- `outbox/`: respostas, com o MESMO nome do pedido.
- Mudanças entram por pull request; o Matheus aprova o merge na `main`.

## Regras
- Nada é publicado sem aprovação do Matheus.
- Repositório PÚBLICO: nunca commitar tokens, chaves, senhas, dados de clientes, código
  do Unnar ou da Vorinn, nem dados reais de uso.
- Posts em PT-BR, 1ª pessoa, no máximo 4 hashtags do nicho.
