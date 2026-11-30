// Catálogo das cenas que a ficha pode pedir. Cada cena só usa a interface (rótulos e telas que qualquer
// usuário vê): nenhuma rota de API, nenhum dado fixo do sistema. As ações de presença e despesa NÃO têm
// volta, por isso a ordem é fixa (ORDEM) e cada rodada usa uma leva nova de dados.
//
// `c` é o contexto montado pelo capturar.mjs: as duas páginas (c.portal, c.painel), os dados da leva
// (c.dados, sem a senha) e os utilitários de captura (png, gravar, pronto, centralizar, rolar…).

const NOME_PORTAL = "Carla"

export const ORDEM = [
  "portal-agenda",
  "portal-confirmar-presenca",
  "portal-check-in",
  "painel-presenca",
  "portal-check-out",
  "portal-lancar-despesa",
  "portal-sino",
  "painel-evento-aberto",
  "painel-despesas",
  "painel-sino",
]

const presenca = c => c.secao(c.portal, "Sua presença")
const botao = (c, nome) => presenca(c).getByRole("button", { name: nome, exact: true })

async function abrirEventoNoPortal(c, evento) {
  await c.portal.goto(`/my-events/${evento.id}?tenantId=${evento.tenantId}`)
  await c.visivel(c.portal.getByRole("heading", { level: 1, name: evento.nome }))
  await c.pronto(c.portal, 500)
}

/** Garante um passo da presença sem gravar (quando a ficha pula a cena anterior). */
async function garantirPasso(c, rotuloAnterior, rotuloSeguinte) {
  if (await botao(c, rotuloAnterior).count()) {
    await botao(c, rotuloAnterior).click()
    await c.visivel(botao(c, rotuloSeguinte))
    await c.pronto(c.portal, 400)
  }
}

/**
 * Uma cena de presença: o botão `acao` vira o botão `seguinte`. A confirmação é gravada num evento
 * futuro (o ensaio); check-in e check-out, no evento de hoje, que a leva já traz confirmado: assim os
 * horários não saem todos no mesmo minuto.
 */
async function passoDePresenca(c, { nome, evento, acao, seguinte, tela, aparece }) {
  const hoje = evento
  await abrirEventoNoPortal(c, hoje)
  if (acao === "Fazer check-in") await garantirPasso(c, "Confirmar presença", "Fazer check-in")
  if (acao === "Fazer check-out") {
    await garantirPasso(c, "Confirmar presença", "Fazer check-in")
    await garantirPasso(c, "Fazer check-in", "Fazer check-out")
  }
  await c.visivel(botao(c, acao))
  await c.centralizar(c.portal, presenca(c))
  await c.pronto(c.portal, 400)
  const caixas = () => ({ secao: presenca(c), etapas: c.portal.getByRole("list", { name: "Etapas da presença" }) })
  if (c.quer(nome, "png")) await c.png(c.portal, `${nome}-antes`, { ...caixas(), botao: botao(c, acao) }, { tela: `${tela} (antes)`, aparece: `Antes do toque: o botão "${acao}".` })
  const executar = async marcar => {
    await c.esperar(c.portal, 1000)
    marcar("toque")
    await botao(c, acao).tap()
    if (seguinte) await c.visivel(botao(c, seguinte))
    else await c.visivel(presenca(c).getByText(/Presença concluída/))
    marcar("mudou")
    await c.pronto(c.portal, 300)
    await c.esperar(c.portal, 1300)
  }
  if (c.quer(nome, "mp4")) await c.gravar(c.portal, nome, executar, caixas, { tela, aparece, principal: "secao" })
  else await executar(() => {})
  if (c.quer(nome, "png")) await c.png(c.portal, nome, caixas(), { tela: `${tela} (depois)`, aparece })
}

export const CATALOGO = {
  "portal-agenda": {
    lado: "portal",
    formatos: ["png", "mp4"],
    async executar(c, nome) {
      const m = c.portal
      const { hoje, formatura } = c.dados.eventos
      await m.goto("/my-events")
      await m.waitForFunction(() => document.querySelectorAll("article").length >= 4, null, { timeout: 60_000 })
      await c.visivel(m.getByRole("button", { name: /^Notificações/ }))
      await c.topo(m)
      await c.pronto(m, 800)
      const caixas = () => ({
        saudacao: m.getByRole("heading", { level: 1 }),
        filtros: m.getByRole("group", { name: "Filtrar agenda" }),
        sino: m.getByRole("button", { name: /^Notificações/ }),
        hoje: c.cartao(m, hoje.nome),
        outraEmpresa: c.cartao(m, formatura.nome),
      })
      const tela = "Portal · Agenda"
      const aparece = `A agenda de ${NOME_PORTAL} no celular, com eventos de duas empresas (Aurora Fotografia e Bruma Eventos); o evento de hoje vem primeiro.`
      if (c.quer(nome, "png")) await c.png(m, nome, caixas(), { tela, aparece })
      if (c.quer(nome, "mp4")) {
        await c.gravar(m, nome, async marcar => {
          await c.esperar(m, 1200)
          marcar("rolagem")
          await c.rolarAte(m, Number.MAX_SAFE_INTEGER, 3200)
          marcar("fim")
          await c.esperar(m, 1200)
        }, caixas, { tela, aparece: `${aparece} A tela rola devagar até o fim.` })
        await c.topo(m)
      }
    },
  },

  "portal-confirmar-presenca": {
    lado: "portal",
    formatos: ["png", "mp4"],
    executar: (c, nome) => passoDePresenca(c, {
      nome,
      evento: c.dados.eventos.ensaio,
      acao: "Confirmar presença",
      seguinte: "Fazer check-in",
      tela: "Portal · Evento da agenda · Sua presença",
      aparece: `${NOME_PORTAL} abre um evento da agenda e toca em "Confirmar presença"; a etapa Confirmado fica marcada com data e hora e o botão vira "Fazer check-in".`,
    }),
  },

  "portal-check-in": {
    lado: "portal",
    formatos: ["png", "mp4"],
    executar: (c, nome) => passoDePresenca(c, {
      nome,
      evento: c.dados.eventos.hoje,
      acao: "Fazer check-in",
      seguinte: "Fazer check-out",
      tela: "Portal · Evento de hoje · Sua presença",
      aparece: `${NOME_PORTAL} toca em "Fazer check-in"; a etapa Check-in fica marcada com o horário e o botão vira "Fazer check-out".`,
    }),
  },

  "portal-check-out": {
    lado: "portal",
    formatos: ["png", "mp4"],
    executar: (c, nome) => passoDePresenca(c, {
      nome,
      evento: c.dados.eventos.hoje,
      acao: "Fazer check-out",
      seguinte: null,
      tela: "Portal · Evento de hoje · Sua presença",
      aparece: `${NOME_PORTAL} toca em "Fazer check-out"; as três etapas ficam marcadas.`,
    }),
  },

  "portal-lancar-despesa": {
    lado: "portal",
    formatos: ["png", "mp4"],
    async executar(c, nome, cena) {
      const m = c.portal
      const casamento = c.dados.eventos.casamento
      const descricao = cena.despesa?.descricao ?? "Estacionamento na visita técnica"
      const valor = cena.despesa?.valor ?? "25,00"
      await abrirEventoNoPortal(c, casamento)
      const despesas = () => c.secao(m, "Despesas")
      await c.centralizar(m, despesas())
      await c.pronto(m, 400)
      const lista = () => m.getByRole("list", { name: "Suas despesas neste evento" })
      const caixasFinais = () => ({
        secao: despesas(),
        lista: lista(),
        nova: lista().getByRole("listitem").filter({ hasText: descricao }),
      })
      const tela = "Portal · Registrar despesa"
      const aparece = `${NOME_PORTAL} abre "Registrar despesa", escreve "${descricao}" e R$ ${valor}, envia, e a despesa entra na lista dela como "Registrada".`
      let pngDoFormulario = null
      const executar = async marcar => {
        await c.esperar(m, 900)
        marcar("toque")
        await despesas().getByRole("link", { name: "Registrar despesa" }).tap()
        await c.visivel(m.getByRole("heading", { level: 1, name: "Registrar despesa" }))
        await c.pronto(m, 500)
        marcar("formulario")
        await m.getByLabel("Descrição").tap()
        await c.digitar(m, m.getByLabel("Descrição"), descricao)
        await m.getByLabel("Valor (R$)").tap()
        await c.digitar(m, m.getByLabel("Valor (R$)"), valor)
        await m.getByRole("heading", { level: 1, name: "Registrar despesa" }).click()
        await c.pronto(m, 500)
        if (c.quer(nome, "png")) {
          pngDoFormulario = await c.png(m, `${nome}-formulario`, {
            titulo: m.getByRole("heading", { level: 1, name: "Registrar despesa" }),
            descricao: m.getByLabel("Descrição"),
            valor: m.getByLabel("Valor (R$)"),
            data: m.getByLabel("Data da despesa"),
            enviar: m.getByRole("button", { name: "Enviar despesa" }),
          }, { tela: `${tela} (formulário)`, aparece: `O formulário preenchido: "${descricao}", R$ ${valor} e a data de hoje.` })
        }
        const enviada = m.waitForResponse(r => r.url().endsWith("/expenses") && r.request().method() === "POST")
        marcar("enviar")
        await m.getByRole("button", { name: "Enviar despesa" }).tap()
        if ((await enviada).status() !== 201) throw new Error("a despesa não foi aceita pela API da máquina")
        await c.visivel(lista().getByText(descricao))
        await c.pronto(m, 300)
        await c.centralizar(m, lista(), 900)
        marcar("na-lista")
        await c.esperar(m, 1400)
      }
      if (c.quer(nome, "mp4")) await c.gravar(m, nome, executar, caixasFinais, { tela, aparece, principal: "secao" })
      else await executar(() => {})
      if (c.quer(nome, "png")) await c.png(m, nome, caixasFinais(), { tela: `${tela} (lista)`, aparece: `A lista "Suas despesas neste evento" com "${descricao}".` })
      return pngDoFormulario
    },
  },

  "portal-sino": {
    lado: "portal",
    formatos: ["png", "mp4"],
    async executar(c, nome) {
      const m = c.portal
      await m.goto("/my-events")
      await m.waitForFunction(() => document.querySelectorAll("article").length >= 4, null, { timeout: 60_000 })
      await c.topo(m)
      await c.pronto(m, 800)
      const sino = () => m.getByRole("button", { name: /^Notificações/ })
      const dialogo = () => m.getByRole("dialog").filter({ has: m.getByRole("heading", { name: "Notificações", exact: true }) })
      const lista = () => dialogo().getByRole("list", { name: "Notificações recebidas" })
      const caixas = () => ({ sino: sino(), painel: dialogo(), lista: lista(), primeiro: lista().getByRole("listitem").first() })
      const tela = "Portal · Sino de avisos"
      const aparece = `${NOME_PORTAL} toca no sino e a lista de avisos abre; o primeiro é a escala num evento da outra empresa ("Você foi escalado num evento").`
      const executar = async marcar => {
        await c.esperar(m, 900)
        marcar("toque")
        await sino().tap()
        await c.visivel(lista())
        marcar("aberto")
        await c.pronto(m, 300)
        await c.esperar(m, 2000)
      }
      if (c.quer(nome, "mp4")) await c.gravar(m, nome, executar, caixas, { tela, aparece, principal: "painel" })
      else await executar(() => {})
      if (c.quer(nome, "png")) await c.png(m, nome, caixas(), { tela, aparece: "A lista de avisos aberta sobre a agenda." })
      await m.keyboard.press("Escape")
    },
  },

  "painel-presenca": {
    lado: "painel",
    formatos: ["png"],
    async executar(c, nome) {
      const d = c.painel
      const hoje = c.dados.eventos.hoje
      await d.goto(`/events/${hoje.id}`)
      await c.visivel(d.getByRole("heading", { level: 1, name: hoje.nome }))
      const equipe = () => c.secao(d, "Equipe")
      await c.visivel(equipe().getByText(c.dados.pessoas.portal))
      await c.topo(d)
      await c.pronto(d, 600)
      const pessoa = n => equipe().getByRole("listitem").filter({ hasText: n })
      const caixas = () => ({
        equipe: equipe(),
        portal: pessoa(c.dados.pessoas.portal),
        confirmado: pessoa(c.dados.pessoas.confirmado),
        aguardando: pessoa(c.dados.pessoas.aguardando),
      })
      const tela = "Painel · Evento de hoje · Equipe"
      const aparece = `A equipe do evento de hoje no painel da empresa, com a situação de cada um: ${c.dados.pessoas.portal} (a situação da captura, por exemplo "Check-in feito"), ${c.dados.pessoas.confirmado} "Confirmado" e ${c.dados.pessoas.aguardando} "Aguardando confirmação".`
      if (c.quer(nome, "mp4")) await c.gravar(d, nome, async () => c.esperar(d, 2500), caixas, { tela, aparece })
      if (c.quer(nome, "png")) await c.png(d, nome, caixas(), { tela, aparece })
    },
  },

  "painel-evento-aberto": {
    lado: "painel",
    formatos: ["png"],
    async executar(c, nome) {
      const d = c.painel
      const casamento = c.dados.eventos.casamento
      await d.goto(`/events/${casamento.id}`)
      await c.visivel(d.getByRole("heading", { level: 1, name: casamento.nome }))
      await c.visivel(d.getByRole("list", { name: "Despesas lançadas pela equipe" }))
      await c.topo(d)
      await c.pronto(d, 700)
      const caixas = () => ({
        titulo: d.getByRole("heading", { level: 1, name: casamento.nome }),
        status: d.getByRole("region", { name: "Status do evento" }),
        resumo: c.secao(d, "Resumo"),
        equipe: c.secao(d, "Equipe"),
        checklist: c.secao(d, "Checklist"),
        servicos: c.secao(d, "Serviços"),
        despesas: c.secao(d, "Despesas"),
      })
      const tela = "Painel · Evento aberto"
      const aparece = "O evento aberto no painel da empresa: situação, resumo, equipe com a situação de cada um, checklist, serviços e despesas."
      if (c.quer(nome, "mp4")) {
        await c.gravar(d, nome, async marcar => {
          await c.esperar(d, 1200)
          marcar("rolagem")
          await c.rolarAte(d, Number.MAX_SAFE_INTEGER, 4500)
          await c.esperar(d, 1200)
        }, caixas, { tela, aparece: `${aparece} A tela rola devagar até o fim.` })
        await c.topo(d)
        await c.pronto(d, 300)
      }
      if (c.quer(nome, "png")) {
        await c.png(d, nome, caixas(), { tela, aparece: `${aparece} Só a primeira tela (o topo da página).` })
        // Página inteira: a barra lateral é fixa e fica só no topo da imagem; use com corte.
        await c.png(d, `${nome}-inteira`, caixas(), { tela: `${tela} (página inteira)`, aparece, fullPage: true })
      }
    },
  },

  "painel-despesas": {
    lado: "painel",
    formatos: ["png"],
    async executar(c, nome) {
      const d = c.painel
      const casamento = c.dados.eventos.casamento
      await d.goto(`/events/${casamento.id}`)
      await c.visivel(d.getByRole("heading", { level: 1, name: casamento.nome }))
      const lista = () => d.getByRole("list", { name: "Despesas lançadas pela equipe" })
      await c.visivel(lista())
      await c.alinharNoTopo(d, c.secao(d, "Despesas"))
      await c.pronto(d, 600)
      // `total`: a linha inteira, com o rótulo "Total lançado" e o valor.
      const caixas = () => ({ secao: c.secao(d, "Despesas"), lista: lista(), total: d.locator("dl").filter({ hasText: "Total lançado" }) })
      const tela = "Painel · Evento · Despesas"
      const aparece = "As despesas do evento no painel da empresa: quem lançou, o quê, quanto e a data, com o total lançado."
      if (c.quer(nome, "mp4")) await c.gravar(d, nome, async () => c.esperar(d, 2500), caixas, { tela, aparece })
      if (c.quer(nome, "png")) await c.png(d, nome, caixas(), { tela, aparece })
    },
  },

  "painel-sino": {
    lado: "painel",
    formatos: ["png"],
    async executar(c, nome) {
      const d = c.painel
      await d.goto("/dashboard")
      await c.visivel(d.getByRole("button", { name: /^Notificações/ }))
      await c.pronto(d, 700)
      const sino = () => d.getByRole("button", { name: /^Notificações/ })
      const dialogo = () => d.getByRole("dialog").filter({ has: d.getByRole("heading", { name: "Notificações", exact: true }) })
      const lista = () => dialogo().getByRole("list", { name: "Notificações recebidas" })
      const caixas = () => ({ sino: sino(), painel: dialogo(), lista: lista(), primeiro: lista().getByRole("listitem").first() })
      const tela = "Painel · Sino de avisos"
      const aparece = "A lista de avisos da empresa aberta: presença e despesas lançadas pela equipe."
      const executar = async marcar => {
        await c.esperar(d, 900)
        marcar("clique")
        await sino().click()
        await c.visivel(lista())
        marcar("aberto")
        await c.pronto(d, 300)
        await c.esperar(d, 2000)
      }
      if (c.quer(nome, "mp4")) await c.gravar(d, nome, executar, caixas, { tela, aparece })
      else await executar(() => {})
      if (c.quer(nome, "png")) await c.png(d, nome, caixas(), { tela, aparece })
      await d.keyboard.press("Escape")
    },
  },
}
