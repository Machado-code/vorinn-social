"""Peças comuns do gerador: caminhos, navegador, ffmpeg, fontes, marcação de texto, regras e prévia."""
import contextlib
import html
import os
import pathlib
import re
import shutil
import struct
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"


class ErroFicha(Exception):
    """Erro de preenchimento da ficha (campo faltando, arquivo inexistente...)."""


class ErroAmbiente(Exception):
    """Falta algo na máquina (Chrome, ffmpeg): a peça não foi gerada."""


# ---------------------------------------------------------------- tipos dos campos da ficha
def numero(v):
    """Número de verdade (o YAML lê `sim`/`true` como bool, que o Python aceita como int)."""
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def exigir_texto(valor, onde):
    """Campo de texto da ficha. O YAML lê 42 como número e [a, b] como lista: os dois viram ErroFicha."""
    if not isinstance(valor, str):
        raise ErroFicha(f"{onde}: precisa ser texto (ponha entre aspas se for só número)")
    return valor


def conferir_comuns(ficha):
    """Campos que valem para todo tipo: saida, legenda e regras_aceitas."""
    for campo in ("saida", "legenda"):
        if ficha.get(campo) is not None:
            exigir_texto(ficha[campo], campo)
    aceitas = ficha.get("regras_aceitas")
    if aceitas is not None and not (isinstance(aceitas, list) and all(isinstance(x, str) for x in aceitas)):
        raise ErroFicha("regras_aceitas: lista de nomes de regras, ex.: [gps, endereco]")


# ---------------------------------------------------------------- caminhos
def caminho_asset(rel):
    """Aceita 'assets/...' ou só o caminho dentro de assets/. Confere se existe."""
    p = pathlib.Path(rel)
    if not p.is_absolute():
        p = ROOT / rel if str(rel).startswith("assets/") else ASSETS / rel
    if not p.exists():
        raise ErroFicha(f"arquivo não encontrado: {rel}")
    return p


def caminho_saida(valor, ficha_path):
    """`saida` da ficha (ou --saida): relativo à raiz do repositório; sem valor, o nome da ficha sem extensão.
    No Windows, '/tmp/...' (costume do Linux) vai para a pasta temporária do sistema, e não para C:\\tmp."""
    if not valor:
        return ficha_path.with_suffix("")
    s = str(valor)
    if os.name == "nt" and re.match(r"[/\\]tmp([/\\]|$)", s):
        return pathlib.Path(tempfile.gettempdir(), s[5:])
    p = pathlib.Path(s)
    return p if p.is_absolute() else ROOT / p


def tamanho_video(arq):
    """(largura, altura) da trilha de vídeo de um MP4 ou MOV, lida do cabeçalho (caixa tkhd), sem ffmpeg.
    None se não achar (ex.: WebM). Não considera rotação (gravação de tela não tem)."""
    def caixas(f, ini, fim):
        pos = ini
        while pos + 8 <= fim:
            f.seek(pos)
            tam, tipo = struct.unpack(">I4s", f.read(8))
            cab = 8
            if tam == 1:
                tam, cab = struct.unpack(">Q", f.read(8))[0], 16
            elif tam == 0:
                tam = fim - pos
            if tam < cab:
                return
            yield tipo, pos + cab, min(pos + tam, fim)
            pos += tam
    try:
        with open(arq, "rb") as f:
            fim = os.fstat(f.fileno()).st_size
            for tipo, a, b in caixas(f, 0, fim):
                for t2, a2, b2 in (caixas(f, a, b) if tipo == b"moov" else ()):
                    for t3, a3, _ in (caixas(f, a2, b2) if t2 == b"trak" else ()):
                        if t3 == b"tkhd":
                            f.seek(a3)
                            f.seek(a3 + (88 if f.read(1)[0] == 1 else 76))
                            w, h = struct.unpack(">II", f.read(8))
                            if w and h:  # a trilha de áudio tem 0x0
                                return round(w / 65536), round(h / 65536)
    except (OSError, struct.error, IndexError):
        pass
    return None


def rel_de(destino_dir, arquivo):
    """Caminho relativo de um arquivo visto da pasta do HTML gerado (file:// se estiver em outra unidade)."""
    try:
        return os.path.relpath(arquivo, destino_dir).replace(os.sep, "/")
    except ValueError:  # Windows: saída e repositório em unidades diferentes
        return pathlib.Path(arquivo).resolve().as_uri()


# ---------------------------------------------------------------- texto
def esc(t):
    return html.escape(str(t), quote=False)


def marcar(texto, abre, fecha):
    """*palavra* vira abre+palavra+fecha; **negrito** vira <strong>. Escapa o resto."""
    t = esc(texto)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\*(.+?)\*", lambda m: abre + m.group(1) + fecha, t)
    return t


def palavras(frase):
    """Divide a frase em (texto, é_chave, colada). *chave* pode ter espaço dentro; a pontuação
    logo depois dela (ex.: *sábado*?) vira um pedaço colado, fora do destaque."""
    out = []
    for m in re.finditer(r"\*([^*]+)\*([^\s*]*)|(\S+)", frase):
        if m.group(1):
            out.append((m.group(1), True, False))
            if m.group(2):
                out.append((m.group(2), False, True))
        else:
            out.append((m.group(3), False, False))
    return out


# ---------------------------------------------------------------- regras de conteúdo
# Saem do PROJETO.md ("O que os textos podem e não podem dizer"). Cada item: (regex, motivo).
REGRAS = [
    ("tempo-real", r"tempo real", "não prometer 'tempo real': o sino atualiza a cada minuto com o Unnar aberto"),
    ("gps", r"\bgps\b|geolocaliza|localiza[çc][ãa]o", "não falar em GPS ou localização"),
    ("prova-presenca", r"prova de presen", "não falar em prova de presença"),
    ("comprovante", r"comprovante|nota fiscal|foto da despesa", "despesa não tem foto nem comprovante"),
    ("reembolso", r"reembols", "o Unnar não faz reembolso"),
    ("aprovacao-despesa", r"aprova(r|[çc][ãa]o|da|do)\b.{0,20}despesa|despesa.{0,30}aprova", "despesa não tem aprovação"),
    ("notificacao", r"notifica[çc][ãa]o (no|pelo) celular|push|com o app fechado", "não prometer notificação no celular com o app fechado"),
    ("app-de-loja", r"app store|play store|loja de apps|baix(e|ar) o app", "o Unnar é web, não é app de loja"),
    ("teste-gratis", r"teste gr[áa]tis|cadastre-se|crie sua conta|per[íi]odo gr[áa]tis", "não há cadastro próprio nem teste grátis"),
    ("orcamento", r"(gera|envia|monta)r? (o |um |seu )?or[çc]amento", "o Unnar não gera nem envia orçamento"),
    ("gravacao", r"grava[çc][ãa]o", "dizer 'tela real', não 'gravação'"),
    ("endereco", r"\brua \w|\bav\. |\bavenida\b|\bcep\b", "não mostrar nem citar endereços"),
    ("gancho-proibido", r"pedi pra ia|comente \w+ que eu|comenta \w+ que eu", "gancho de IA ou pedido de comentário com palavra-chave estão fora"),
    ("banco-proprio", r"pr[óo]prio banco|tudo fica num banco", "não dizer 'cada empresa tem o próprio banco' nem 'tudo fica num banco só da empresa': clientes, eventos, equipe e despesas ficam num banco só de cada empresa (03/12/2026)"),
]


def conferir_texto(textos, aceitos=()):
    """Devolve avisos (onde, trecho, motivo) para cada regra violada, menos as aceitas na ficha."""
    avisos = []
    for onde, t in textos:
        baixo = str(t).lower()
        for nome, padrao, motivo in REGRAS:
            if nome in aceitos:
                continue
            m = re.search(padrao, baixo)
            if m:
                avisos.append((onde, m.group(0), motivo, nome))
    return avisos


# ---------------------------------------------------------------- navegador e ffmpeg
@contextlib.contextmanager
def abrir_playwright():
    """sync_playwright() em que a falha de subir o driver vira ErroAmbiente (num Linux mínimo falta, por
    exemplo, a libatomic1). O que der errado depois, no corpo do `with`, passa como está."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise ErroAmbiente("falta o pacote playwright: pip install -r gerador/requirements.txt") from e
    gerente = sync_playwright()
    try:
        p = gerente.__enter__()
    except Exception as e:
        raise ErroAmbiente(f"o driver do Playwright não subiu. Detalhe: {(str(e).splitlines() or [type(e).__name__])[0]}") from e
    with contextlib.ExitStack() as pilha:
        pilha.push(gerente)  # só o __exit__: o __enter__ já foi feito acima
        yield p


def chrome():
    """Google Chrome: CHROME_PATH ou o lugar padrão no Linux, no macOS e no Windows.
    None = Chromium do Playwright (`playwright install chromium`), que não toca o MP4 H.264 das telas."""
    exe = os.environ.get("CHROME_PATH")
    if exe:
        if not os.path.isfile(exe):
            raise ErroAmbiente(f"CHROME_PATH não aponta para um arquivo: {exe}")
        return exe
    candidatos = ["/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/opt/google/chrome/chrome",
                  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
    for var in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        if os.environ.get(var):
            candidatos.append(os.path.join(os.environ[var], "Google", "Chrome", "Application", "chrome.exe"))
    return next((c for c in candidatos if os.path.isfile(c)), None)


def abrir(p, largura, altura):
    exe = chrome()
    args = ["--no-sandbox", "--allow-file-access-from-files", "--autoplay-policy=no-user-gesture-required"]
    try:
        br = p.chromium.launch(executable_path=exe, args=args)
    except Exception as e:  # playwright Error: executável ausente ou que não abre
        raise ErroAmbiente(f"o navegador não abriu ({exe or 'Chromium do Playwright'}). Instale o Google Chrome ou "
                           f"defina CHROME_PATH. Detalhe: {str(e).splitlines()[0]}") from e
    pg = br.new_page(viewport={"width": largura, "height": altura}, device_scale_factor=1)
    return br, pg


def ffmpeg():
    """Executável do ffmpeg: FFMPEG (caminho ou nome) ou o `ffmpeg` do PATH."""
    nome = os.environ.get("FFMPEG") or "ffmpeg"
    exe = shutil.which(nome)
    if not exe:
        raise ErroAmbiente(f"ffmpeg não encontrado ({nome}): instale ou defina FFMPEG com o caminho do executável")
    return exe


# Inter e Gelasio do sistema quando existem; senão, as de assets/fonts (OFL, Google Fonts). Só entra o
# @font-face da família que falta, para não mudar a aparência onde a fonte do sistema já está instalada.
# A Inter é a 3.19, a das peças aprovadas (a 4 quebra as linhas em outro lugar).
FONTES = {
    "Inter": [("Inter-slnt-wght.ttf", "normal", "100 900")],
    "Gelasio": [("Gelasio-wght.ttf", "normal", "400 700"), ("Gelasio-Italic-wght.ttf", "italic", "400 700")],
    # letra parecida com a do sistema do computador, para as cenas de tela (Selawik 1.01, OFL)
    "Selawik": [("Selawik-Regular.ttf", "normal", "400"), ("Selawik-Semibold.ttf", "normal", "600")],
}


def css_fontes(pg, url_de):
    """@font-face das famílias de FONTES que o navegador não acha no sistema. `url_de(caminho)` dá o
    endereço do arquivo visto pelo HTML (relativo ou file://)."""
    css = []
    for nome in pg.evaluate(JS_FONTES, list(FONTES)):
        avisar(f"aviso: fonte {nome} não instalada no sistema; usando a de assets/fonts")
        for arq, estilo, peso in FONTES[nome]:
            css.append(f"@font-face{{font-family:'{nome}';src:url('{url_de(ASSETS / 'fonts' / arq)}') format('truetype');"
                       f"font-weight:{peso};font-style:{estilo}}}")
    return "".join(css)


# Confere fontes pela largura do texto (document.fonts.check não serve para fontes do sistema).
JS_FONTES = """(nomes) => {
  const c = document.createElement('canvas').getContext('2d');
  const s = 'Gerencie menos, crie mais 0123456789';
  return nomes.filter(n => {
    c.font = '40px monospace'; const a = c.measureText(s).width;
    c.font = `40px '${n}', monospace`; const b = c.measureText(s).width;
    return Math.abs(a - b) < 0.5;
  });
}"""

JS_IMAGENS = """() => [...document.images].filter(i => !i.complete || i.naturalWidth === 0).map(i => i.getAttribute('src'))
  .concat([...document.querySelectorAll('video')].filter(v => v.readyState < 2).map(v => v.getAttribute('src')))"""


# ---------------------------------------------------------------- prévia
def folha_previa(imagens, saida, largura=300, rotulos=None):
    """Junta as imagens lado a lado numa folha pequena (para conferir gastando pouco)."""
    from PIL import Image, ImageDraw
    ims = [Image.open(i).convert("RGB") for i in imagens]
    if not ims:
        return None
    alt = int(ims[0].height * largura / ims[0].width)
    folha = Image.new("RGB", (len(ims) * (largura + 8) - 8, alt + (26 if rotulos else 0)), (32, 32, 36))
    d = ImageDraw.Draw(folha)
    for k, im in enumerate(ims):
        folha.paste(im.resize((largura, alt)), (k * (largura + 8), 0))
        if rotulos:
            d.text((k * (largura + 8) + 6, alt + 6), str(rotulos[k]), fill=(200, 200, 200))
    folha.save(saida, quality=82)
    return saida


def avisar(msg):
    print(msg, file=sys.stderr)
