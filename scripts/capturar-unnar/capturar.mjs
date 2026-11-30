// Captura telas reais do Unnar rodando NESTA máquina, com dados de demonstração, a partir de uma ficha YAML.
// Saída: PNG e MP4 em assets/unnar/telas/AAAA-MM-DD/ e um manifesto.yaml com a tela, o tamanho, a duração,
// o que aparece e as caixas em pixels de cada arquivo (para o `corte` e os `destaques` do gerador).
//
//   node scripts/capturar-unnar/capturar.mjs <ficha.yaml> [--previa] [--substituir]
//
// Variáveis de ambiente (nenhuma credencial fica no repositório):
//   UNNAR_WEB_DIR   clone do web do Unnar; o script sobe o próprio `next dev` a partir dele
//   UNNAR_DADOS     arquivo da leva de demonstração (contas, ids e a senha da leva), FORA deste repositório
//   FFMPEG          ffmpeg com libx264 (só para MP4)
//   UNNAR_API_URL   API da máquina (padrão http://127.0.0.1:5231)
//   UNNAR_WEB_PORTA porta do `next dev` que o script sobe (padrão 3400)
//
// Saída do processo: 0 OK · 1 REVISAR (erro inesperado numa cena) · 2 ERRO NA FICHA (ou no ambiente pedido)
// · 3 TRAVA (algo fora desta máquina, porta ocupada, API que não responde, /api do Next que não é a API da
// máquina, sinal de borda externa, ou PROBLEMA no texto da tela: endereço, telefone, documento, endereço da
// máquina). Em 1, 2 e 3 nada é gravado em assets/ e o conjunto anterior fica como estava.
import { spawn, spawnSync } from "node:child_process"
import { copyFileSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, renameSync, rmSync, statSync, writeFileSync } from "node:fs"
import net from "node:net"
import os from "node:os"
import path from "node:path"
import { fileURLToPath } from "node:url"
import { chromium } from "playwright"
import YAML from "yaml"
import { CATALOGO, ORDEM } from "./cenas.mjs"

const AQUI = path.dirname(fileURLToPath(import.meta.url))
const REPO = path.resolve(AQUI, "..", "..")
const LOCAIS = new Set(["127.0.0.1", "localhost", "[::1]", "::1"])
const FUNDO = { escuro: "0x0E0D12", claro: "0xF5F1E8" }
const CELULAR = { viewport: { width: 390, height: 844 }, dpr: 3 }
const PAINEL = { viewport: { width: 1440, height: 900 }, dpr: 2 }
// MP4 do celular: 1080x1920, com a tela em 888x1920 e faixas de 96 px (o mesmo quadro das gravações antigas).
const MP4_CELULAR = { w: 1080, h: 1920, telaW: 888, x0: 96 }
const MP4_PAINEL = { w: 1920, h: 1200 }
// Cabeçalho fixo (celular e painel) e barra de baixo (celular), em px CSS: as caixas são recortadas por eles.
const CABECALHO_CSS = 56
const BARRA_CSS = 72
// Geometria da tela real no gerador (gerador/reel_mesa.py e modelos/reel_mesa.html.j2, 30/11; só leitura):
// - celular: 600 px de largura, borda de 10, topo em y=300; cartão: 940 px, borda de 1, topo em y=330;
// - a altura da tela não passa de 960, e o fundo dela não passa de y=1290;
// - a nota "Tela real do Unnar, com dados de exemplo." (Inter 26 px, uma linha, 31 px no Chromium) começa 18 px
//   abaixo da tela e não pode passar de y=1296. Contamos 32 px para a nota (1 px de folga).
const GERADOR = { celular: { largura: 600, borda: 10, topo: 300 }, cartao: { largura: 940, borda: 1, topo: 330 } }
const NOTA_PX = 32
/** Altura máxima do `corte` (em pixels do vídeo) para a tela caber no formato do gerador, nota incluída. */
function altoMaximo(formato, larguraDoCorte) {
  const { largura, borda, topo } = GERADOR[formato]
  const alturaNoReel = Math.min(960, 1290 - topo, 1296 - 18 - NOTA_PX - topo)
  return Math.floor(((alturaNoReel - 2 * borda) * larguraDoCorte) / (largura - 2 * borda))
}

/** O que o CSS da captura esconde (vai para o manifesto). Nada de dado nem de texto do produto. */
const ESCONDIDO = [
  "o indicador do modo de desenvolvimento do Next e o seletor de ambiente da API (só existem na máquina)",
  "os avisos flutuantes (toasts) e as barras de rolagem",
  "o cursor de texto",
  "os botões de excluir e remover",
]
const CSS = `
  nextjs-portal { display: none !important; }
  button[title^="API:"] { display: none !important; }
  [data-sonner-toaster] { display: none !important; }
  html { scrollbar-width: none !important; }
  ::-webkit-scrollbar { display: none !important; }
  * { caret-color: transparent !important; }
  [data-slot=button][data-variant=destructive], button[aria-label^="Remover"] { visibility: hidden !important; }
`

// Texto da tela: PROBLEMA impede o arquivo de sair; AVISO vai para o manifesto (regras do PROJETO.md).
const PROBLEMAS = [
  ["endereco", /\b(rua|avenida|av\.|estrada|rodovia|alameda|travessa)\s+\S+|\bcep\b|\b\d{5}-\d{3}\b/i],
  ["telefone", /\(?\b(?!00\b)\d{2}\)?\s?9?\d{4}-?\d{4}\b/],
  ["documento", /\b\d{3}\.\d{3}\.\d{3}-\d{2}\b|\b\d{2}\.\d{3}\.\d{3}\/\d{4}-\d{2}\b/],
  ["ambiente", /localhost|127\.0\.0\.1|homolog|:(3000|3100|3400|5220|5231|8025)\b/i],
]
const AVISOS = [
  ["tempo-real", /tempo real/i],
  ["gps", /\bgps\b|geolocaliza|localiza[çc][ãa]o/i],
  ["prova-presenca", /prova de presen/i],
  ["comprovante", /comprovante|nota fiscal/i],
  ["reembolso", /reembols/i],
  ["aprovacao-despesa", /aprova(r|[çc][ãa]o|da|do)\b.{0,20}despesa|despesa.{0,30}aprova/i],
  ["notificacao", /notifica[çc][ãa]o (no|pelo) celular|\bpush\b|com o app fechado/i],
  ["app-de-loja", /app store|play store|loja de apps|baix(e|ar) o app/i],
  ["teste-gratis", /teste gr[áa]tis|cadastre-se|crie sua conta/i],
  ["email", /[\w.+-]+@[\w-]+(\.[\w-]+)+/],
]

class Trava extends Error {}
class ErroDaFicha extends Error {}

// ── Argumentos e ficha ─────────────────────────────────────────────────────────────────────────────
const args = process.argv.slice(2)
const PREVIA = args.includes("--previa")
const SUBSTITUIR = args.includes("--substituir")
const arquivoDaFicha = args.find(a => !a.startsWith("--"))

const rel = p => path.relative(REPO, p).split(path.sep).join("/")
const dentro = (pai, filho) => {
  const r = path.relative(pai, filho)
  return r !== "" && !r.startsWith("..") && !path.isAbsolute(r)
}
const hojeLocal = () => {
  const d = new Date()
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`
}

function lerFicha() {
  if (!arquivoDaFicha) throw new ErroDaFicha("uso: node scripts/capturar-unnar/capturar.mjs <ficha.yaml> [--previa] [--substituir]")
  const caminho = path.resolve(arquivoDaFicha)
  if (!existsSync(caminho)) throw new ErroDaFicha(`ficha não encontrada: ${arquivoDaFicha}`)
  let f
  try { f = YAML.parse(readFileSync(caminho, "utf8")) } catch (e) { throw new ErroDaFicha(`YAML inválido: ${e.message}`) }
  if (!f || f.tipo !== "captura-unnar") throw new ErroDaFicha("tipo: captura-unnar é obrigatório")
  const tema = f.tema ?? "escuro"
  if (!(tema in FUNDO)) throw new ErroDaFicha("tema: escuro ou claro")
  const data = String(f.data ?? hojeLocal())
  if (!/^\d{4}-\d{2}-\d{2}$/.test(data)) throw new ErroDaFicha("data: AAAA-MM-DD")
  const saidaBase = path.resolve(REPO, f.saida ?? "assets/unnar/telas")
  if (!dentro(path.join(REPO, "assets"), saidaBase) && saidaBase !== path.join(REPO, "assets")) {
    throw new ErroDaFicha("saida: precisa ficar dentro de assets/ deste repositório")
  }
  if (!Array.isArray(f.cenas) || f.cenas.length === 0) throw new ErroDaFicha("cenas: lista com pelo menos uma cena")
  const vistas = new Set()
  const cenas = f.cenas.map((c, i) => {
    const cena = typeof c === "string" ? { cena: c } : c
    if (!cena?.cena || !CATALOGO[cena.cena]) {
      throw new ErroDaFicha(`cenas[${i}]: cena desconhecida "${cena?.cena}". Catálogo: ${ORDEM.join(", ")}`)
    }
    if (vistas.has(cena.cena)) throw new ErroDaFicha(`cenas[${i}]: "${cena.cena}" repetida`)
    vistas.add(cena.cena)
    const formatos = cena.formatos ?? CATALOGO[cena.cena].formatos
    if (!Array.isArray(formatos) || formatos.length === 0 || formatos.some(x => x !== "png" && x !== "mp4")) {
      throw new ErroDaFicha(`cenas[${i}].formatos: lista com png e/ou mp4`)
    }
    if (cena.despesa) {
      const { descricao, valor } = cena.despesa
      if (typeof descricao !== "string" || !descricao.trim() || descricao.length > 120) throw new ErroDaFicha(`cenas[${i}].despesa.descricao: texto de 1 a 120 caracteres`)
      if (!/^\d{1,6}(,\d{2})?$/.test(String(valor ?? ""))) throw new ErroDaFicha(`cenas[${i}].despesa.valor: como "25,00"`)
    }
    return { ...cena, formatos }
  })
  cenas.sort((a, b) => ORDEM.indexOf(a.cena) - ORDEM.indexOf(b.cena))
  return { caminho, tema, data, saida: path.join(saidaBase, data), cenas, toques: f.toques !== false }
}

// ── Trava, camada 1: endereços e ambiente ───────────────────────────────────────────────────────────
function urlLocal(nome, valor) {
  let u
  try { u = new URL(valor) } catch { throw new Trava(`${nome} não é uma URL`) }
  if (u.protocol !== "http:" || !LOCAIS.has(u.hostname)) throw new Trava(`${nome} precisa ser http nesta máquina (127.0.0.1 ou localhost)`)
  if (u.port === "3000") throw new Trava(`${nome}: a porta 3000 é recusada`)
  return u.origin
}

function lerAmbiente(ficha) {
  const api = urlLocal("UNNAR_API_URL", process.env.UNNAR_API_URL ?? "http://127.0.0.1:5231")
  const porta = Number(process.env.UNNAR_WEB_PORTA ?? 3400)
  if (!Number.isInteger(porta) || porta < 1024 || porta > 65535 || porta === 3000) throw new Trava("UNNAR_WEB_PORTA inválida (e nunca 3000)")
  const webDir = process.env.UNNAR_WEB_DIR
  const nextBin = webDir && path.join(webDir, "node_modules", "next", "dist", "bin", "next")
  if (!webDir || !existsSync(nextBin)) throw new ErroDaFicha("UNNAR_WEB_DIR: o clone do web do Unnar, com node_modules instalado")
  const dadosArq = process.env.UNNAR_DADOS
  if (!dadosArq || !existsSync(dadosArq)) throw new ErroDaFicha("UNNAR_DADOS: o arquivo da leva de demonstração")
  // O arquivo da leva tem a senha: dentro deste repositório, ele poderia ser commitado.
  if (dentro(REPO, path.resolve(dadosArq))) throw new Trava("UNNAR_DADOS não pode ficar dentro deste repositório")
  let dados
  try { dados = JSON.parse(readFileSync(dadosArq, "utf8")) } catch { throw new ErroDaFicha("UNNAR_DADOS não é um JSON válido") }
  for (const campo of ["senha", "contas", "eventos", "pessoas", "dia"]) {
    if (!dados[campo]) throw new ErroDaFicha(`UNNAR_DADOS sem o campo "${campo}"`)
  }
  const querMp4 = ficha.cenas.some(c => c.formatos.includes("mp4"))
  const ffmpeg = process.env.FFMPEG
  if (querMp4 && (!ffmpeg || !existsSync(ffmpeg))) throw new ErroDaFicha("FFMPEG: o executável do ffmpeg (com libx264), para os MP4")
  return { api, porta, base: `http://127.0.0.1:${porta}`, webDir, nextBin, dados, ffmpeg }
}

const portaOcupada = porta => new Promise(resolve => {
  const s = net.connect({ host: "127.0.0.1", port: porta })
  s.once("connect", () => { s.destroy(); resolve(true) })
  s.once("error", () => resolve(false))
  s.setTimeout(1500, () => { s.destroy(); resolve(false) })
})

const sinalDeBorda = cabecalhos => Boolean(cabecalhos.get?.("cf-ray") ?? cabecalhos["cf-ray"]) ||
  /cloudflare/i.test(cabecalhos.get?.("server") ?? cabecalhos.server ?? "")

// ── Trava, camada 2: o script sobe o próprio Next, preso à API da máquina ───────────────────────────
function subirNext(amb, pastaTemp) {
  const env = {}
  for (const [k, v] of Object.entries(process.env)) {
    if (/^(NEXT_PUBLIC_|API_)/.test(k) || k === "NODE_ENV" || k === "PORT" || k === "HOSTNAME") continue
    env[k] = v
  }
  Object.assign(env, {
    API_PROXY_TARGET: amb.api,              // destino único do /api: a API desta máquina
    API_LOCAL_URL: amb.api,
    API_HOMOLOG_URL: "http://127.0.0.1:9",  // segundo cinto: uma porta onde ninguém escuta
    NEXT_PUBLIC_API_URL: "/api",
    NEXT_TELEMETRY_DISABLED: "1",
  })
  const log = path.join(pastaTemp, "next-dev.log")
  const proc = spawn(process.execPath, [amb.nextBin, "dev", "-p", String(amb.porta), "-H", "127.0.0.1"], {
    cwd: amb.webDir, env, stdio: ["ignore", "pipe", "pipe"], windowsHide: true,
  })
  const linhas = []
  const guardar = b => { linhas.push(b.toString()); writeFileSync(log, linhas.join("")) }
  proc.stdout.on("data", guardar)
  proc.stderr.on("data", guardar)
  return proc
}

function pararProcesso(proc) {
  if (!proc || proc.exitCode !== null) return
  if (process.platform === "win32") {
    // Caminho absoluto: um taskkill.exe na pasta atual não roda no lugar do do sistema.
    const taskkill = path.join(process.env.SystemRoot ?? "C:\\Windows", "System32", "taskkill.exe")
    spawnSync(taskkill, ["/pid", String(proc.pid), "/T", "/F"], { stdio: "ignore" })
  } else proc.kill("SIGTERM")
}

async function esperarNext(amb, proc) {
  const limite = Date.now() + 180_000
  while (Date.now() < limite) {
    if (proc.exitCode !== null) throw new Trava("o next dev parou na subida (veja se outro next dev usa o mesmo clone)")
    try {
      const r = await fetch(`${amb.base}/login`, { redirect: "manual" })
      if (r.status === 200) return
    } catch {}
    await new Promise(r => setTimeout(r, 1000))
  }
  throw new Trava("o next dev não respondeu em 3 min")
}

/**
 * Prova de que o /api do Next é a API DESTA máquina, e não outra do mesmo código. A conta do portal da
 * leva só existe no banco desta máquina, e a senha é aleatória por rodada. Um token emitido agora pela
 * API local (endereço já validado) para essa conta tem de ser aceito pelo /api do Next com a MESMA
 * resposta. Uma API remota não conhece a conta nem a chave que assinou o token, e responde 401. A senha
 * nunca passa pelo Next: só o token, que não vale em outro servidor.
 */
async function conferirProxy(amb) {
  const postar = (caminho, corpo) => fetch(`${amb.api}/api${caminho}`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo), redirect: "manual",
  })
  const entrada = await postar("/auth/login", { email: amb.dados.contas.portal, password: amb.dados.senha })
  if (entrada.status !== 200) throw new Trava("a API desta máquina não aceitou a conta da leva (rode um seed novo)")
  const sessao = await entrada.json()
  let token = sessao.accessToken
  if (!token && sessao.sessionToken) {
    const escolha = await postar("/auth/select-tenant", { sessionToken: sessao.sessionToken, tenantId: null })
    if (escolha.status === 200) token = (await escolha.json()).accessToken
  }
  if (!token) throw new Trava("a API desta máquina não deu sessão para a conta da leva")
  const pedir = base => fetch(`${base}/api/professional/my-events`, { headers: { Authorization: `Bearer ${token}` }, redirect: "manual" })
  const direto = await pedir(amb.api)
  const peloNext = await pedir(amb.base)
  const [a, b] = [await direto.text(), await peloNext.text()]
  if (sinalDeBorda(peloNext.headers) || direto.status !== 200 || peloNext.status !== 200 || a !== b) {
    throw new Trava("o /api do Next não é a API desta máquina: a conta da leva não foi reconhecida do mesmo jeito")
  }
}

// ── Utilitários de captura ─────────────────────────────────────────────────────────────────────────
function dimensoesPng(arquivo) {
  const b = readFileSync(arquivo)
  return [b.readUInt32BE(16), b.readUInt32BE(20)]
}

function dimensoesJpeg(buf) {
  for (let i = 2; i < buf.length - 9;) {
    if (buf[i] !== 0xff) return null
    const marca = buf[i + 1]
    const tam = buf.readUInt16BE(i + 2)
    if (marca >= 0xc0 && marca <= 0xc3) return [buf.readUInt16BE(i + 7), buf.readUInt16BE(i + 5)]
    i += 2 + tam
  }
  return null
}

function duracaoMp4(ffmpeg, arquivo) {
  const r = spawnSync(ffmpeg, ["-hide_banner", "-i", arquivo], { encoding: "utf8" })
  const m = /Duration:\s*(\d+):(\d+):([\d.]+)/.exec(r.stderr ?? "")
  return m ? +(Number(m[1]) * 3600 + Number(m[2]) * 60 + Number(m[3])).toFixed(2) : null
}

function conferirTexto(texto) {
  const limpo = texto.replace(/\(00\)\s?0{4,5}-0{4}/g, "")
  const problemas = PROBLEMAS.filter(([, re]) => re.test(limpo)).map(([n]) => n)
  const avisos = AVISOS.filter(([, re]) => re.test(limpo)).map(([n]) => n)
  return { problemas, avisos }
}

const arred = v => Math.round(v)

async function main() {
  const t0 = Date.now()
  const ficha = lerFicha()
  const amb = lerAmbiente(ficha)
  if (existsSync(ficha.saida) && readdirSync(ficha.saida).length && !SUBSTITUIR) {
    throw new ErroDaFicha(`${rel(ficha.saida)} já tem arquivos: use --substituir ou outra data`)
  }
  if (amb.dados.dia !== hojeLocal()) console.log(`⚠ a leva é de ${amb.dados.dia}: "hoje" e os horários ficam incoerentes. Rode um seed novo.`)

  const saude = await fetch(`${amb.api}/health/ready`).catch(() => null)
  if (!saude?.ok) throw new Trava("a API desta máquina não respondeu /health/ready")
  if (await portaOcupada(amb.porta)) throw new Trava(`a porta ${amb.porta} já está em uso: o script só usa o Next que ele mesmo sobe`)
  if (PREVIA) {
    console.log(`OK (prévia): ficha com ${ficha.cenas.length} cena(s), ambiente na máquina, saída em ${rel(ficha.saida)}`)
    return 0
  }

  const temp = mkdtempSync(path.join(os.tmpdir(), "capturar-unnar-"))
  const staging = path.join(temp, "saida")
  mkdirSync(staging)
  let next = null
  const navegadores = []
  const travas = []
  const bloqueados = new Set()
  const arquivos = []
  const revisar = []

  try {
    console.log("subindo o next dev (preso à API desta máquina)…")
    next = subirNext(amb, temp)
    await esperarNext(amb, next)
    await conferirProxy(amb)
    console.log(`✓ web em ${amb.porta}, /api conferido`)

    const tema = ficha.tema === "claro" ? "light" : "dark"

    async function novaPagina(tipo) {
      const lado = tipo === "portal" ? CELULAR : PAINEL
      // Um navegador por lado: sem a escala forçada, o screencast entrega quadros em pixels CSS
      // (390x844), e o MP4 sairia ampliado e borrado. Com ela, os quadros vêm em 1170x2532.
      const navegador = await chromium.launch({ headless: true, args: [`--force-device-scale-factor=${lado.dpr}`] })
      navegadores.push(navegador)
      const ctx = await navegador.newContext({
        baseURL: amb.base,
        locale: "pt-BR",
        timezoneId: "America/Sao_Paulo",
        colorScheme: tema,
        viewport: lado.viewport,
        deviceScaleFactor: lado.dpr,
        ...(tipo === "portal" ? { isMobile: true, hasTouch: true } : {}),
        serviceWorkers: "block",
      })
      // Camada 3: o navegador só fala com o Next desta máquina.
      await ctx.route("**/*", rota => {
        const u = new URL(rota.request().url())
        if (u.protocol === "data:" || u.protocol === "blob:" || u.origin === amb.base) return rota.continue()
        bloqueados.add(u.host || u.protocol)
        return rota.abort("blockedbyclient")
      })
      await ctx.addCookies([{ name: "unnar_api_target", value: "local", url: amb.base }])
      await ctx.addInitScript(({ css, tema, toques }) => {
        try {
          localStorage.setItem("theme", tema)
          localStorage.setItem("unnar:onboarding:off", "1")
        } catch {}
        // Check-in sem localização: a coordenada é opcional e não é gravada.
        try {
          Object.defineProperty(navigator, "geolocation", {
            configurable: true,
            value: { getCurrentPosition: (_ok, erro) => setTimeout(() => erro?.({ code: 1, message: "negado" }), 0), watchPosition: () => 0, clearWatch: () => {} },
          })
        } catch {}
        const por = () => {
          if (document.getElementById("captura-css")) return
          const s = document.createElement("style")
          s.id = "captura-css"
          s.textContent = css
          document.head.appendChild(s)
        }
        document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", por) : por()
        if (toques) {
          window.addEventListener("pointerdown", e => {
            const d = document.createElement("div")
            Object.assign(d.style, {
              position: "fixed", left: `${e.clientX - 22}px`, top: `${e.clientY - 22}px`, width: "44px", height: "44px",
              borderRadius: "50%", background: "rgba(237,232,223,.30)", border: "2px solid rgba(237,232,223,.85)",
              pointerEvents: "none", zIndex: "2147483647", transition: "opacity .45s ease, transform .45s ease",
            })
            document.documentElement.appendChild(d)
            requestAnimationFrame(() => requestAnimationFrame(() => { d.style.opacity = "0"; d.style.transform = "scale(1.6)" }))
            setTimeout(() => d.remove(), 650)
          }, true)
        }
      }, { css: CSS, tema, toques: ficha.toques })
      const page = await ctx.newPage()
      page.lado = tipo
      // Camada 4: resposta do /api com sinal de borda externa para tudo.
      page.on("response", r => {
        if (r.url().startsWith(`${amb.base}/api/`) && sinalDeBorda(r.headers())) travas.push("resposta do /api com sinal de borda externa")
      })
      page.on("pageerror", e => console.log(`⚠ erro na página (${tipo}): ${e.message.slice(0, 160)}`))
      return page
    }

    const checarTrava = () => { if (travas.length) throw new Trava(travas[0]) }
    const esperar = async (page, ms) => { await page.waitForTimeout(ms); checarTrava() }
    const visivel = (loc, timeout = 45_000) => loc.first().waitFor({ state: "visible", timeout })
    async function pronto(page, folga = 450) {
      const t0 = Date.now()
      await page.waitForLoadState("networkidle", { timeout: 15_000 }).catch(() => {})
      const t1 = Date.now()
      await page.waitForFunction(() => !document.querySelector('[data-slot="skeleton"], [aria-busy="true"]'), null, { timeout: 45_000 })
      const t2 = Date.now()
      await page.evaluate(() => document.fonts.ready)
      if (process.env.CAPTURA_DEBUG) console.log(`    pronto: rede ${t1 - t0} ms, esqueleto ${t2 - t1} ms, fontes ${Date.now() - t2} ms`)
      if (page.lado === "painel") await page.mouse.move(1436, 896)
      await page.waitForTimeout(folga)
      checarTrava()
    }
    const topo = page => page.evaluate(() => scrollTo({ top: 0, behavior: "instant" }))
    const secao = (page, titulo) => page.locator("section").filter({ has: page.getByRole("heading", { level: 2, name: titulo, exact: true }) })
    const cartao = (page, nome) => page.getByRole("article").filter({ has: page.getByRole("heading", { name: nome, exact: true }) })
    // Durante uma gravação, `ativo` permite andar o vídeo quadro a quadro (ver `gravar`).
    let ativo = null
    const pausa = ms => new Promise(r => setTimeout(r, ms))

    async function rolarAte(page, y, ms) {
      if (ativo?.page === page) {
        // Gravando: a rolagem anda um passo por quadro do vídeo (30 por segundo), por mais que o
        // navegador demore a entregar cada quadro em alta resolução.
        const { inicio, alvo } = await page.evaluate(y => ({
          inicio: scrollY,
          alvo: Math.max(0, Math.min(y, document.documentElement.scrollHeight - innerHeight)),
        }), y)
        const passos = Math.max(1, Math.round((ms / 1000) * 30))
        for (let i = 1; i <= passos; i++) {
          const p = i / passos
          const e = p < 0.5 ? 2 * p * p : 1 - Math.pow(-2 * p + 2, 2) / 2
          await ativo.passo(() => page.evaluate(v => scrollTo(0, v), inicio + (alvo - inicio) * e), 1 / 30)
        }
        return
      }
      await page.evaluate(async ({ y, ms }) => {
        const inicio = scrollY
        const alvo = Math.max(0, Math.min(y, document.documentElement.scrollHeight - innerHeight))
        const t0 = performance.now()
        await new Promise(fim => {
          const passo = t => {
            const p = Math.min(1, (t - t0) / ms)
            const e = p < 0.5 ? 2 * p * p : 1 - Math.pow(-2 * p + 2, 2) / 2
            scrollTo(0, inicio + (alvo - inicio) * e)
            p < 1 ? requestAnimationFrame(passo) : fim()
          }
          requestAnimationFrame(passo)
        })
      }, { y, ms })
    }
    /** Põe o elemento no meio da área útil (no celular, entre o cabeçalho e a barra de baixo). */
    async function centralizar(page, loc, ms = 0) {
      const y = await loc.first().evaluate((el, celular) => {
        const r = el.getBoundingClientRect()
        const cima = celular ? 56 : 0
        const baixo = celular ? 72 : 0
        const util = innerHeight - cima - baixo
        return scrollY + r.top - cima - Math.max(0, (util - r.height) / 2)
      }, page.lado === "portal")
      if (ms > 0) await rolarAte(page, y, ms)
      else await page.evaluate(v => scrollTo({ top: Math.max(0, v), behavior: "instant" }), y)
    }
    /** Põe o topo do elemento logo abaixo do cabeçalho fixo (56 px CSS), com folga de 24 px. */
    async function alinharNoTopo(page, loc) {
      const y = await loc.first().evaluate(el => scrollY + el.getBoundingClientRect().top - 56 - 24)
      await page.evaluate(v => scrollTo({ top: Math.max(0, v), behavior: "instant" }), y)
    }

    /**
     * Caixas em pixels do arquivo, RECORTADAS à parte que se vê:
     * - pelo contêiner com rolagem ou corte em volta (ex.: a lista do sino, que rola dentro do balão);
     * - na tela (sem página inteira), pelo cabeçalho fixo e, no celular, pela barra de baixo, a menos que o
     *   próprio elemento esteja num bloco fixo (o cabeçalho, a barra, um balão aberto).
     * Caixa que não sobra nada é descartada.
     */
    async function medir(page, caixas, escala, quadro, deslocamento = { x: 0, y: 0 }, paginaInteira = false) {
      const lado = page.lado === "portal" ? CELULAR : PAINEL
      const vw = lado.viewport.width
      const vh = lado.viewport.height
      const cima = CABECALHO_CSS
      const baixo = page.lado === "portal" ? vh - BARRA_CSS : vh
      const fora = []
      const saida = {}
      for (const [nome, loc] of Object.entries(caixas ?? {})) {
        // Sem esperar: elemento que não está na tela agora (ex.: a lista do sino antes do toque) fica de fora.
        const naTela = await loc.first().isVisible().catch(() => false)
        const b = naTela
          ? await loc.first().evaluate(el => {
            const r = el.getBoundingClientRect()
            let [x0, y0, x1, y1] = [r.left, r.top, r.right, r.bottom]
            let fixo = false
            for (let p = el; p && p !== document.body && p !== document.documentElement; p = p.parentElement) {
              const s = getComputedStyle(p)
              if (s.position === "fixed" || s.position === "sticky") fixo = true
              if (p !== el && /auto|scroll|hidden|clip/.test(`${s.overflowX} ${s.overflowY}`)) {
                const q = p.getBoundingClientRect()
                x0 = Math.max(x0, q.left); y0 = Math.max(y0, q.top); x1 = Math.min(x1, q.right); y1 = Math.min(y1, q.bottom)
              }
            }
            return { x0, y0, x1, y1, fixo }
          }, undefined, { timeout: 2000 }).catch(() => null)
          : null
        if (!b) { fora.push(nome); continue }
        let { x0, y0, x1, y1 } = b
        if (!paginaInteira) {
          x0 = Math.max(0, x0)
          x1 = Math.min(vw, x1)
          y0 = Math.max(b.fixo ? 0 : cima, y0)
          y1 = Math.min(b.fixo ? vh : baixo, y1)
        }
        const px = {
          x: Math.max(0, arred(deslocamento.x + (x0 + (escala.rolX ?? 0)) * escala.x)),
          y: Math.max(0, arred(deslocamento.y + (y0 + (escala.rolY ?? 0)) * escala.y)),
        }
        const fim = {
          x: Math.min(quadro[0], arred(deslocamento.x + (x1 + (escala.rolX ?? 0)) * escala.x)),
          y: Math.min(quadro[1], arred(deslocamento.y + (y1 + (escala.rolY ?? 0)) * escala.y)),
        }
        if (fim.x <= px.x || fim.y <= px.y) continue
        saida[nome] = { x: px.x, y: px.y, w: fim.x - px.x, h: fim.y - px.y }
      }
      return { caixas: saida, fora }
    }

    async function texto(page) {
      return page.evaluate(() => document.body.innerText)
    }

    /** Junta as conferências de texto de vários instantes (avisos sem repetir). */
    function juntar(conferencias) {
      return {
        problemas: [...new Set(conferencias.flatMap(c => c.problemas))],
        avisos: [...new Set(conferencias.flatMap(c => c.avisos))],
      }
    }

    /**
     * Qualquer PROBLEMA de texto (endereço, telefone, documento, endereço da máquina) para a rodada INTEIRA:
     * nada vai para assets/, e o conjunto anterior fica como estava.
     */
    function registrar(item, conferido) {
      if (conferido.problemas.length) {
        throw new Trava(`PROBLEMA em ${item.nome}: ${conferido.problemas.join(", ")}. Nada foi gravado em assets/`)
      }
      item.avisos = conferido.avisos
      arquivos.push(item)
      return item
    }

    /** Digita como uma pessoa: no vídeo, cerca de 14 letras por segundo. */
    async function digitar(page, loc, textoDigitado) {
      if (ativo?.page !== page) return loc.fill(textoDigitado)
      for (const letra of textoDigitado) await ativo.passo(() => loc.pressSequentially(letra), 1 / 14)
    }

    async function png(page, nome, caixas, { tela, aparece, fullPage = false } = {}) {
      checarTrava()
      // Foto tirada no meio de uma gravação: o tempo dela não entra no vídeo.
      const inicioDaFoto = performance.now() / 1000
      const descontar = () => { if (ativo?.page === page) ativo.descontar(performance.now() / 1000 - inicioDaFoto) }
      const lado = page.lado === "portal" ? CELULAR : PAINEL
      if (fullPage) await topo(page)
      await page.waitForTimeout(150)
      const rol = fullPage ? await page.evaluate(() => ({ x: scrollX, y: scrollY })) : { x: 0, y: 0 }
      const conferido = conferirTexto(await texto(page))
      const destino = path.join(staging, `${nome}.png`)
      await page.screenshot({ path: destino, fullPage, animations: "disabled", caret: "hide" })
      const [w, h] = dimensoesPng(destino)
      const { caixas: cx, fora } = await medir(page, caixas, { x: lado.dpr, y: lado.dpr, rolX: rol.x, rolY: rol.y }, [w, h], undefined, fullPage)
      if (fora.length) revisar.push(`AVISO em ${nome}.png: caixas não achadas (${fora.join(", ")})`)
      descontar()
      return registrar({
        nome: `${nome}.png`, formato: "png", lado: page.lado, tela, aparece, dimensoes: [w, h],
        origem: { viewport: [lado.viewport.width, lado.viewport.height], escala: lado.dpr, pagina_inteira: fullPage },
        caixas: cx,
      }, conferido)
    }

    async function gravar(page, nome, roteiro, caixas, { tela, aparece, principal } = {}) {
      checarTrava()
      const lado = page.lado === "portal" ? CELULAR : PAINEL
      const celular = page.lado === "portal"
      const escala = celular
        ? { x: MP4_CELULAR.telaW / lado.viewport.width, y: MP4_CELULAR.h / lado.viewport.height }
        : { x: MP4_PAINEL.w / lado.viewport.width, y: MP4_PAINEL.h / lado.viewport.height }
      const quadroMp4 = celular ? [MP4_CELULAR.w, MP4_CELULAR.h] : [MP4_PAINEL.w, MP4_PAINEL.h]
      const desloc = { x: celular ? MP4_CELULAR.x0 : 0, y: 0 }
      const noInicio = await medir(page, caixas(), escala, quadroMp4, desloc)
      // Texto da tela no início, a cada marca do roteiro e no fim: o que aparece no meio do vídeo também
      // passa pela conferência (um aviso que some antes do fim continua valendo para o arquivo).
      const textos = [texto(page)]
      let naoLidas = 0 // marcas em que o texto não pôde ser lido (ex.: a página trocando): vira AVISO
      const pasta = path.join(temp, `quadros-${nome}`)
      mkdirSync(pasta)
      const quadros = []
      const marcas = {}
      let n = 0
      let tamanhoDoQuadro = null
      // Relógio do vídeo: o tempo real menos a "dívida" (o que o navegador demorou além do passo pedido
      // nas animações controladas, e as fotos tiradas no meio). O screencast só manda quadro quando a
      // tela muda, e em 1170x2532 manda poucos por segundo: sem isso, a rolagem sairia aos saltos.
      let divida = 0
      let aguardando = null
      const real = () => performance.now() / 1000
      const relogio = () => real() - divida
      const proximoQuadro = (limiteMs = 400) => new Promise(resolve => {
        const t = setTimeout(() => { aguardando = null; resolve(false) }, limiteMs)
        aguardando = () => { clearTimeout(t); aguardando = null; resolve(true) }
      })
      const tCaptura = real()
      const dbg = rotulo => { if (process.env.CAPTURA_DEBUG) console.log(`    ${nome} ${rotulo}: ${(real() - tCaptura).toFixed(2)} s`) }
      dbg("antes do start")
      await page.screencast.start({
        size: { width: lado.viewport.width * lado.dpr, height: lado.viewport.height * lado.dpr },
        quality: 90,
        onFrame: ({ data }) => {
          const t = relogio()
          const arq = path.join(pasta, `${String(n++).padStart(5, "0")}.jpg`)
          writeFileSync(arq, data)
          tamanhoDoQuadro ??= dimensoesJpeg(data)
          quadros.push({ arq, t })
          aguardando?.()
        },
      })
      try {
        // O vídeo começa no primeiro quadro: espera ele chegar antes do roteiro.
        dbg("depois do start")
        if (!quadros.length) await proximoQuadro(5000)
        dbg(`primeiro quadro (${quadros.length})`)
        ativo = {
          page,
          descontar: seg => { divida += seg },
          async passo(acao, seg) {
            const ini = real()
            const espera = proximoQuadro()
            await acao()
            await espera
            const gasto = real() - ini
            if (gasto > seg) divida += gasto - seg
            else await pausa((seg - gasto) * 1000)
          },
        }
        await roteiro(nomeDaMarca => {
          marcas[nomeDaMarca] = relogio()
          textos.push(texto(page).catch(() => { naoLidas++; return "" }))
        })
        dbg("fim do roteiro")
      } finally {
        ativo = null
        await page.screencast.stop()
        dbg("depois do stop")
      }
      const fim = relogio()
      const tCodificacao = real()
      if (quadros.length === 0) throw new Error(`${nome}: nenhum quadro gravado`)
      const zero = quadros[0].t
      // Lista do concat: cada quadro dura até o próximo chegar (o screencast só manda quadro quando a tela muda).
      const linhas = ["ffconcat version 1.0"]
      quadros.forEach((q, i) => {
        const dur = (i + 1 < quadros.length ? quadros[i + 1].t : fim) - q.t
        linhas.push(`file '${path.basename(q.arq)}'`, `duration ${Math.max(dur, 0.001).toFixed(4)}`)
      })
      linhas.push(`file '${path.basename(quadros.at(-1).arq)}'`)
      writeFileSync(path.join(pasta, "lista.txt"), `${linhas.join("\n")}\n`)
      const filtro = celular
        ? `scale=${MP4_CELULAR.telaW}:${MP4_CELULAR.h}:flags=lanczos,pad=${MP4_CELULAR.w}:${MP4_CELULAR.h}:${MP4_CELULAR.x0}:0:color=${FUNDO[ficha.tema]},setsar=1,fps=30,format=yuv420p`
        : `scale=${MP4_PAINEL.w}:${MP4_PAINEL.h}:flags=lanczos,setsar=1,fps=30,format=yuv420p`
      const destino = path.join(staging, `${nome}.mp4`)
      const r = spawnSync(amb.ffmpeg, [
        "-hide_banner", "-loglevel", "error", "-y", "-filter_threads", "2", "-f", "concat", "-safe", "0", "-i", path.join(pasta, "lista.txt"),
        "-vf", filtro, "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-threads", "2",
        "-map_metadata", "-1", "-movflags", "+faststart", destino,
      ], { stdio: ["ignore", "ignore", "pipe"], encoding: "utf8" })
      if (r.status !== 0) throw new Error(`ffmpeg falhou em ${nome}: ${(r.stderr ?? "").slice(0, 300)}`)
      rmSync(pasta, { recursive: true, force: true })
      console.log(`  · ${nome}.mp4: ${quadros.length} quadros, ${(fim - quadros[0].t).toFixed(1)} s de vídeo, captura ${(tCodificacao - tCaptura).toFixed(1)} s, ffmpeg ${(real() - tCodificacao).toFixed(1)} s`)
      // Caixas em pixels do MP4: no estado final (`caixas`) e no primeiro quadro (`caixas_no_inicio`).
      const { caixas: cx, fora } = await medir(page, caixas(), escala, quadroMp4, desloc)
      if (fora.length) revisar.push(`AVISO em ${nome}.mp4: caixas não achadas (${fora.join(", ")})`)
      textos.push(texto(page))
      const conferido = juntar((await Promise.all(textos)).map(conferirTexto))
      if (naoLidas) revisar.push(`AVISO em ${nome}.mp4: texto não lido em ${naoLidas} marca(s) do roteiro (essas marcas não foram conferidas)`)
      const momentos = Object.fromEntries(Object.entries(marcas).map(([k, t]) => [k, +Math.max(0, t - zero).toFixed(2)]))
      const area = celular ? [MP4_CELULAR.x0, 0, MP4_CELULAR.telaW, MP4_CELULAR.h] : [0, 0, MP4_PAINEL.w, MP4_PAINEL.h]
      const extra = {}
      if (celular) {
        // Corte sugerido: a caixa principal da cena com 40 px de folga, na largura toda da tela, limitado à
        // altura que o gerador aceita em cada formato (o do cartão é bem mais baixo que o do celular).
        const alvo = principal && cx[principal]
        const y = alvo ? Math.max(0, alvo.y - 40) : 0
        const altura = alvo ? alvo.h + 80 : MP4_CELULAR.h
        const corte = max => [MP4_CELULAR.x0, y, MP4_CELULAR.telaW, Math.min(MP4_CELULAR.h - y, altura, max)]
        extra.corte_sugerido = corte(altoMaximo("celular", MP4_CELULAR.telaW))
        extra.corte_sugerido_formato = "celular"
        extra.corte_sugerido_cartao = corte(altoMaximo("cartao", MP4_CELULAR.telaW))
      } else {
        extra.nota_do_corte = "no gerador, informe tela.corte: o corte padrão é o dos vídeos do portal"
      }
      return registrar({
        nome: `${nome}.mp4`, formato: "mp4", lado: page.lado, tela, aparece,
        dimensoes: quadroMp4,
        duracao: duracaoMp4(amb.ffmpeg, destino), fps: 30,
        origem: { viewport: [lado.viewport.width, lado.viewport.height], escala: lado.dpr, quadro_capturado: tamanhoDoQuadro, quadros: quadros.length },
        area_da_tela: area, ...extra, momentos, caixas: cx, caixas_no_inicio: noInicio.caixas,
      }, conferido)
    }

    const quer = (nome, formato) => ficha.cenas.find(c => c.cena === nome)?.formatos.includes(formato)
    const precisa = lado => ficha.cenas.some(c => CATALOGO[c.cena].lado === lado)

    async function entrar(page, email, destino) {
      await page.goto("/login")
      await pronto(page, 300)
      // Campo preenchido antes da hidratação do React volta vazio: confere e preenche de novo.
      const campoEmail = page.getByLabel("E-mail")
      const campoSenha = page.getByLabel("Senha", { exact: true })
      for (let vez = 1; ; vez++) {
        await campoEmail.fill(email)
        await campoSenha.fill(amb.dados.senha)
        await page.waitForTimeout(300)
        if ((await campoEmail.inputValue()) === email && (await campoSenha.inputValue()) === amb.dados.senha) break
        if (vez === 5) throw new Error("o formulário de entrada não guardou o e-mail e a senha")
        await page.waitForTimeout(1000)
      }
      await page.getByRole("button", { name: "Entrar" }).click()
      await page.waitForURL(destino, { timeout: 90_000 })
      await pronto(page)
    }

    const c = {
      dados: { ...amb.dados, senha: undefined },
      quer, png, gravar, pronto, esperar, visivel, topo, secao, cartao, rolarAte, centralizar, alinharNoTopo, digitar,
    }
    if (precisa("portal")) {
      c.portal = await novaPagina("portal")
      console.log("entrando no portal…")
      await entrar(c.portal, amb.dados.contas.portal, /\/my-events/)
      // Aquecimento: o next dev compila cada rota na primeira visita (fora da gravação).
      const { hoje, casamento } = amb.dados.eventos
      await c.portal.goto(`/my-events/${hoje.id}?tenantId=${hoje.tenantId}`)
      await pronto(c.portal, 200)
      await c.portal.goto(`/my-events/${casamento.id}/expenses/new?tenantId=${casamento.tenantId}`)
      await pronto(c.portal, 200)
    }
    if (precisa("painel")) {
      c.painel = await novaPagina("painel")
      console.log("entrando no painel…")
      await entrar(c.painel, amb.dados.contas.painel, /\/dashboard/)
      await c.painel.goto(`/events/${amb.dados.eventos.casamento.id}`)
      await pronto(c.painel, 200)
    }

    for (const cena of ficha.cenas) {
      const t = Date.now()
      await CATALOGO[cena.cena].executar(c, cena.cena, cena)
      checarTrava()
      console.log(`✓ ${cena.cena} (${((Date.now() - t) / 1000).toFixed(1)} s)`)
    }
    checarTrava()

    // O manifesto é montado e conferido ANTES de qualquer arquivo sair do rascunho para o repositório.
    const manifesto = {
      gerado_em: new Date().toISOString(),
      ficha: dentro(REPO, ficha.caminho) ? rel(ficha.caminho) : path.basename(ficha.caminho),
      tema: ficha.tema,
      nota: "Tela real do Unnar, com dados de exemplo.",
      a_captura_esconde: ESCONDIDO,
      toques_desenhados: ficha.toques,
      arquivos: arquivos.map(({ nome, ...resto }) => ({
        arquivo: rel(path.join(ficha.saida, nome)),
        ...resto,
        bytes: statSync(path.join(staging, nome)).size,
      })),
    }
    // Listas curtas e caixas numa linha só ({x, y, w, h}), sem âncoras do YAML.
    const doc = new YAML.Document(manifesto, { aliasDuplicateObjects: false })
    const soEscalares = itens => itens.length > 0 && itens.every(i => {
      const v = YAML.isPair(i) ? i.value : i
      return YAML.isScalar(v) && String(v.value).length <= 40
    })
    YAML.visit(doc, {
      Seq: (_, no) => { if (soEscalares(no.items)) no.flow = true },
      Map: (_, no) => { if (soEscalares(no.items)) no.flow = true },
    })
    const yaml = doc.toString({ lineWidth: 0 })
    const usuario = os.userInfo().username
    if (/[A-Za-z]:[\\/]|\\Users\\|\/Users\//.test(yaml) || (usuario.length > 2 && yaml.toLowerCase().includes(usuario.toLowerCase())) || /localhost|127\.0\.0\.1/.test(yaml)) {
      throw new Error("o manifesto citaria caminho local, usuário ou endereço da máquina")
    }
    writeFileSync(path.join(staging, "manifesto.yaml"), `# Gerado por scripts/capturar-unnar/capturar.mjs — não editar à mão.\n${yaml}`)
    checarTrava()

    // Só agora, com TODAS as cenas prontas e conferidas no rascunho, o conjunto vai para assets/:
    // 1. os novos são copiados para uma pasta irmã `<data>.novo-<pid>` (mesmo disco);
    // 2. com --substituir, o conjunto anterior (só o que o manifesto anterior listava, e ele) é MOVIDO para
    //    `<data>.velho-<pid>`;
    // 3. os novos são movidos para a pasta da data.
    // Se um passo falhar (ex.: arquivo aberto num visualizador, no Windows), os dois passos são desfeitos e o
    // conjunto anterior volta como estava. A `.velho` só é apagada no sucesso.
    const novos = [...arquivos.map(a => a.nome), "manifesto.yaml"]
    const irma = `${ficha.saida}.novo-${process.pid}`
    const velha = `${ficha.saida}.velho-${process.pid}`
    rmSync(irma, { recursive: true, force: true })
    mkdirSync(irma, { recursive: true })
    const velhosMovidos = [] // [origem, destino]
    const novosMovidos = []
    try {
      for (const n of novos) copyFileSync(path.join(staging, n), path.join(irma, n))
      mkdirSync(ficha.saida, { recursive: true })
      const anterior = path.join(ficha.saida, "manifesto.yaml")
      if (SUBSTITUIR && existsSync(anterior)) {
        const listados = (YAML.parse(readFileSync(anterior, "utf8"))?.arquivos ?? [])
          .map(a => path.resolve(REPO, String(a.arquivo ?? "")))
          .filter(p => dentro(ficha.saida, p) && existsSync(p))
        mkdirSync(velha, { recursive: true })
        for (const p of [...listados, anterior]) {
          const destino = path.join(velha, path.basename(p))
          renameSync(p, destino)
          velhosMovidos.push([p, destino])
        }
      }
      for (const n of novos) {
        const origem = path.join(irma, n)
        const destino = path.join(ficha.saida, n)
        renameSync(origem, destino)
        novosMovidos.push([origem, destino])
      }
    } catch (erro) {
      const presos = []
      for (const [origem, destino] of novosMovidos.reverse()) {
        try { renameSync(destino, origem) } catch { presos.push(rel(destino)) }
      }
      for (const [origem, destino] of velhosMovidos.reverse()) {
        try { renameSync(destino, origem) } catch { presos.push(rel(origem)) }
      }
      if (existsSync(velha) && readdirSync(velha).length === 0) rmSync(velha, { recursive: true, force: true })
      const restaurado = presos.length === 0
        ? "o conjunto anterior foi restaurado"
        : `NÃO consegui restaurar: ${presos.join(", ")} (confira ${rel(velha)})`
      throw new Error(`não consegui trocar o conjunto em ${rel(ficha.saida)} (${erro.code ?? erro.message}); ${restaurado}. Feche o que estiver usando os arquivos e rode de novo`)
    } finally {
      rmSync(irma, { recursive: true, force: true })
    }
    rmSync(velha, { recursive: true, force: true })
    if (bloqueados.size) console.log(`ℹ pedidos bloqueados (fora da máquina): ${[...bloqueados].join(", ")}`)
    console.log(`\n${arquivos.length} arquivo(s) em ${rel(ficha.saida)} + manifesto.yaml (${((Date.now() - t0) / 1000).toFixed(0)} s)`)
    for (const linha of revisar) console.log(linha)
    const avisos = arquivos.filter(a => a.avisos.length).map(a => `${a.nome}: ${a.avisos.join(", ")}`)
    if (avisos.length) console.log(`AVISO (regras do PROJETO.md no texto da tela; ver o manifesto):\n  ${avisos.join("\n  ")}`)
    console.log("OK")
    return 0
  } catch (erro) {
    // Diagnóstico: uma foto de cada página no ponto da falha, numa pasta temporária FORA do repositório.
    if (!(erro instanceof Trava)) {
      const diag = path.join(os.tmpdir(), `capturar-unnar-falha-${Date.now()}`)
      for (const navegador of navegadores) {
        for (const ctx of navegador.contexts()) {
          for (const p of ctx.pages()) {
            mkdirSync(diag, { recursive: true })
            await p.screenshot({ path: path.join(diag, `${p.lado}.png`) }).catch(() => {})
            console.error(`  ${p.lado}: parou em ${new URL(p.url()).pathname}`)
          }
        }
      }
      if (existsSync(diag)) console.error(`  fotos da falha: ${diag}`)
    }
    throw erro
  } finally {
    for (const navegador of navegadores) await navegador.close().catch(() => {})
    pararProcesso(next)
    rmSync(temp, { recursive: true, force: true, maxRetries: 3, retryDelay: 500 })
  }
}

main().then(
  codigo => process.exit(codigo),
  erro => {
    if (erro instanceof Trava) { console.error(`TRAVA: ${erro.message}`); process.exit(3) }
    if (erro instanceof ErroDaFicha) { console.error(`ERRO NA FICHA: ${erro.message}`); process.exit(2) }
    console.error(`REVISAR: ${erro.message}`)
    process.exit(1)
  },
)
