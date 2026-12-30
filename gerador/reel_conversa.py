"""Reel "conversa": parece a gravação da tela de um celular num grupo de equipe (modelo aprovado em 30/12/2026).

A ficha traz o gancho, as mensagens e o fecho com a tela real do Unnar; os tempos, o teclado, o "digitando..."
e os sons saem sozinhos. Sem rosto, sem voz e sem música. Guia dos campos: gerador/README.md."""
import json
import math
import os
import pathlib
import subprocess
import tempfile
import wave

from . import comum
from .comum import ErroAmbiente, ErroFicha

FPS = 30
FUNDOS = {
    "festa": "radial-gradient(circle at 35% 40%,#ffe2b8 0 7%,transparent 8%),radial-gradient(circle at 62% 30%,#fff0cf 0 5%,transparent 6%),radial-gradient(circle at 75% 60%,#ffd79a 0 8%,transparent 9%),linear-gradient(#2c2440,#7b4a4a 65%,#2a1c22)",
    "por-do-sol": "radial-gradient(circle at 50% 38%,#ffd9b0 0 18%,transparent 19%),linear-gradient(#f59f6c,#b34f7a 55%,#2b4a6f 56%)",
    "caixa-de-som": "radial-gradient(circle,#222 0 20%,#777 21% 26%,#222 27% 48%,#555 49%)",
    "sem-foto": "radial-gradient(circle at 50% 38%,#fff 0 20%,transparent 21%),radial-gradient(circle at 50% 100%,#fff 0 38%,transparent 39%),#aab0c0",
    "flor": "radial-gradient(circle at 40% 45%,#ffe27a 0 16%,#fff 17% 38%,transparent 39%),#5a9c62",
    "praia": "linear-gradient(#7cc3ee 45%,#2f7fae 46% 70%,#e8d3a0 71%)",
    "camera": "radial-gradient(circle,#9fc6ff 0 12%,#1d2740 13% 30%,#e9e9ee 31% 38%,#2b2b33 39%)",
}
CORES = ["#b0457d", "#b4562a", "#1d7f6b", "#2a62b4", "#6a4bc0", "#8a6a12"]
CAMPOS = ("eu", "de", "texto", "audio", "aviso", "banner", "rascunho", "hora", "antes", "pausa", "foto", "participantes")


def _teclas(texto, ini):
    """Instantes de cada tecla, com ritmo irregular (igual a cada geração)."""
    t, out = ini, []
    for i, c in enumerate(texto):
        t += .024 + .028 * abs(math.sin(i * 2.3)) + (.02 if c == " " else 0)
        out.append(round(t, 3))
    return out


def montar_fecho(ficha, html_dir, textos):
    """Fecho com a tela real do Unnar (igual em todos os Reels de cena; `fundo: claro` troca a cor)."""
    f, texto = ficha["fecho"], comum.exigir_texto
    tela = f.get("tela") if isinstance(f, dict) else None
    if not (isinstance(f, dict) and f.get("titulo") and isinstance(tela, dict) and tela.get("arquivo")):
        raise ErroFicha("fecho: {titulo: ..., tela: {arquivo: ..., corte: [x, y, w, h], destaque: [x, y, w, h]}}")
    for k in ("corte", "destaque"):
        if tela.get(k) and not (isinstance(tela[k], list) and len(tela[k]) == 4 and all(comum.numero(v) for v in tela[k])):
            raise ErroFicha(f"fecho.tela.{k}: [x, y, largura, altura] em pixels da imagem")
    if f.get("fundo", "escuro") not in ("escuro", "claro"):
        raise ErroFicha("fecho.fundo: escuro ou claro")
    claro = f.get("fundo") == "claro"
    nota = f.get("nota", "Tela real do Unnar, com dados de exemplo.")
    textos += [("fecho", texto(f["titulo"], "fecho.titulo")), ("fecho", texto(nota, "fecho.nota"))]
    return {"fecho": {"titulo": comum.marcar(f["titulo"].strip(), "<em>", "</em>").replace("\n", "<br>"), "nota": nota, "claro": claro,
                      "img": comum.rel_de(html_dir, comum.caminho_asset(tela["arquivo"])), "corte": tela.get("corte"), "destaque": tela.get("destaque")},
            "logo": comum.rel_de(html_dir, comum.ASSETS / "marca" / f"unnar-horizontal-fundo-{'claro' if claro else 'escuro'}.svg")}


def montar(ficha, html_dir):
    for campo in ("gancho", "conversa", "mensagens", "fecho"):
        if not ficha.get(campo):
            raise ErroFicha(f"falta o campo {campo}")
    texto = comum.exigir_texto
    textos = [("gancho", texto(ficha["gancho"], "gancho"))]
    c = ficha["conversa"]
    if not isinstance(c, dict) or not c.get("nome"):
        raise ErroFicha("conversa: {nome: ..., sub: ..., foto: ..., grupo: true}")
    if c.get("foto", "festa") not in FUNDOS:
        raise ErroFicha(f"conversa.foto: use {', '.join(FUNDOS)}")
    textos.append(("conversa", texto(c["nome"], "conversa.nome")))
    if not isinstance(ficha["mensagens"], list):
        raise ErroFicha("mensagens: precisa ser uma lista")

    grupo, itens, digitando, subs, sons, teclas = bool(c.get("grupo")), [], [], [], [], []
    campo_txt = []            # o que aparece no campo de texto: {ini, fim, texto, teclas}
    pessoas, t, hora = {}, 0.0, ""
    for i, m in enumerate(ficha["mensagens"]):
        onde = f"mensagens[{i + 1}]"
        if not isinstance(m, dict) or any(k not in CAMPOS for k in m):
            raise ErroFicha(f"{onde}: campos aceitos: {', '.join(CAMPOS)}")
        hora = texto(m["hora"], f"{onde}.hora (entre aspas)") if m.get("hora") else hora
        for k in ("eu", "texto", "aviso", "rascunho"):
            if m.get(k):
                textos.append((onde, texto(m[k], f"{onde}.{k}")))
        pausa = m.get("pausa", None)
        if pausa is not None and not comum.numero(pausa):
            raise ErroFicha(f"{onde}.pausa: segundos, em número")
        if m.get("eu"):
            if m.get("antes"):
                itens.append({"t": -9, "eu": True, "x": m["eu"], "h": hora})
                continue
            ini = t + (.1 if t == 0 else (.35 if pausa is None else pausa))
            ks = _teclas(m["eu"], ini)
            t = ks[-1] + .2
            campo_txt.append({"ini": ini, "fim": t, "texto": m["eu"], "teclas": ks})
            teclas += ks
            itens.append({"t": round(t, 3), "eu": True, "x": m["eu"], "h": hora})
            sons.append((t, "envio"))
        elif m.get("rascunho"):
            ini = t + (.7 if pausa is None else pausa)
            ks = [round(ini + .11 * k, 3) for k in range(len(m["rascunho"]))]
            t = ks[-1] + .3
            campo_txt.append({"ini": ini, "fim": 1e6, "texto": m["rascunho"], "teclas": ks})
            teclas += ks
        elif m.get("aviso"):
            t += 1.5 if pausa is None else pausa
            itens.append({"t": round(t, 3), "aviso": m["aviso"]})
            sons.append((t, "aviso"))
            if m.get("participantes"):
                subs.append({"t": round(t, 3), "x": str(m["participantes"])})
        elif m.get("banner"):
            b = m["banner"]
            if not isinstance(b, dict) or not b.get("de") or not b.get("texto"):
                raise ErroFicha(f"{onde}: banner: {{de: ..., texto: ..., foto: ...}}")
            if b.get("foto", "sem-foto") not in FUNDOS:
                raise ErroFicha(f"{onde}.banner.foto: use {', '.join(FUNDOS)}")
            textos += [(onde, texto(b["de"], onde)), (onde, texto(b["texto"], onde))]
            t += 1.1 if pausa is None else pausa
            itens.append({"t": round(t, 3), "banner": True, "de": b["de"], "x": b["texto"], "fundo": FUNDOS[b.get("foto", "sem-foto")],
                          "ate": round(t + max(1.9, 1.0 + .045 * len(b["texto"])), 3)})
            sons.append((t, "banner"))
            t += .5
        elif m.get("de"):
            nome = texto(m["de"], f"{onde}.de")
            if not (m.get("texto") or m.get("audio")):
                raise ErroFicha(f"{onde}: quem escreve precisa de texto ou audio")
            if nome not in pessoas:
                foto = m.get("foto") or list(FUNDOS)[1 + len(pessoas) % (len(FUNDOS) - 1)]
                if foto not in FUNDOS:
                    raise ErroFicha(f"{onde}.foto: use {', '.join(FUNDOS)}")
                pessoas[nome] = {"cor": CORES[len(pessoas) % len(CORES)], "fundo": FUNDOS[foto]}
            t0 = t
            t += max(1.05, .75 + .032 * len(m.get("texto") or "x" * 26)) if pausa is None else pausa
            if m.get("antes"):
                t, quando = t0, -9
            else:
                quando = round(t, 3)
                digitando.append({"ini": round(max(t0 + .35, t - .85), 3), "fim": quando,
                                  "x": (f"{nome} está " if grupo else "") + ("gravando áudio..." if m.get("audio") else "digitando...")})
                sons.append((t, "chega"))
            itens.append({"t": quando, "de": nome if grupo else "", "x": m.get("texto"), "audio": m.get("audio"), "h": hora, **pessoas[nome]})
        else:
            raise ErroFicha(f"{onde}: use eu, de, aviso, banner ou rascunho")

    fecho = montar_fecho(ficha, html_dir, textos)
    if ficha.get("legenda"):
        textos.append(("legenda", ficha["legenda"]))
    fim = round(t + (.9 if campo_txt and campo_txt[-1]["fim"] == 1e6 else 1.6), 2)
    total = round(fim + 2.9, 2)
    dados = {"gancho": [comum.esc(x) for x in ficha["gancho"].strip().split("\n")],
             "conversa": {"nome": c["nome"], "sub": str(c.get("sub", "online")), "fundo": FUNDOS[c.get("foto", "festa")], "grupo": grupo},
             "itens": itens, "digitando": digitando, "subs": subs, "campo": campo_txt, "fim": fim, "total": total,
             **fecho}
    return dados, sons, teclas, textos


def _audio(arq, total, sons, teclas):
    import numpy as np
    sr = 44100
    x, rng = np.zeros(int(sr * total)), np.random.default_rng(3)

    def por(t0, s):
        i = int(sr * t0)
        s = s[:max(0, len(x) - i)]
        x[i:i + len(s)] += s

    def tom(t0, f0, f1, d, v, q):
        n = int(sr * d)
        t = np.arange(n) / sr
        por(t0, np.sin(2 * np.pi * np.cumsum(np.linspace(f0, f1, n)) / sr) * np.exp(-t * q) * v)
    for k in teclas:
        n = int(sr * .022)
        t = np.arange(n) / sr
        por(k, (rng.normal(0, 1, n) * np.exp(-t * 260) * .16 + np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 300) * .12) * rng.uniform(.7, 1))
    for t, s in sons:
        if s == "envio":
            tom(t, 480, 900, .14, .45, 14)
        elif s == "chega":
            tom(t, 880, 880, .12, .35, 22)
            tom(t + .075, 1175, 1175, .22, .35, 22)
        elif s == "clique":
            for d in (0, .07):
                n = int(sr * .012)
                por(t + d, rng.normal(0, 1, n) * np.exp(-np.arange(n) / sr * 500) * .4)
        elif s == "tampa":
            tom(t, 120, 52, .22, .9, 20)
            n = int(sr * .05)
            por(t, rng.normal(0, 1, n) * np.exp(-np.arange(n) / sr * 90) * .35)
        elif s == "banner":
            tom(t, 1320, 1320, .16, .4, 16)
            tom(t + .11, 1760, 1760, .3, .4, 12)
        else:
            tom(t, 330, 150, .35, .4, 9)
    x += np.convolve(rng.normal(0, .02, len(x)), np.ones(60) / 60, "same")
    x = np.clip(x, -1, 1) * .75
    with wave.open(str(arq), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((x * 32767).astype("<i2").tobytes())


JS_CHECAR = """() => { const p = [], b = e => e.getBoundingClientRect();
  if (b(document.getElementById('fim')).height && getComputedStyle(document.getElementById('fim')).opacity == '1') {
    if (b(document.getElementById('logo')).bottom > 1500) p.push('o fecho passou da área segura (1500 px): encurte o título ou o corte');
    return p; }
  if (document.querySelectorAll('#hook span').length > 2) p.push('gancho com mais de 2 linhas');
  document.querySelectorAll('#hook span').forEach(e => { if (b(e).width > 960) p.push('linha do gancho larga demais: quebre com \\\\n'); });
  if (document.querySelector('#hd h2').scrollWidth > 800) p.push('nome da conversa longo demais');
  return p; }"""


def gerar(ficha_path, ficha, so_previa=False, quadros=None):
    return gravar(ficha_path, ficha, montar, "reel_conversa.html", JS_CHECAR, so_previa, quadros)


def gravar(ficha_path, ficha, montar, modelo_html, js_checar, so_previa, quadros, crf=19):
    """Monta, confere e grava um Reel de cena (conversa, pasta...): `montar` dá os dados e o modelo tem ready() e seek(t)."""
    comum.conferir_comuns(ficha)
    ff_exe = None if so_previa else comum.ffmpeg()
    ficha_path = pathlib.Path(ficha_path).resolve()
    saida = comum.caminho_saida(ficha.get("saida"), ficha_path)
    saida.parent.mkdir(parents=True, exist_ok=True)
    html_path = saida.with_suffix(".html")
    dados, sons, teclas, textos = montar(ficha, html_path.parent)
    avisos = comum.conferir_texto(textos, ficha.get("regras_aceitas") or ())
    total = dados["total"]
    marcos = [i["t"] + .45 for i in dados["itens"] if i["t"] > 0] + dados.get("marcos", [])
    momentos = quadros or [0.0, 1.0] + marcos + [dados["fim"] - .1, total - .5]
    momentos = sorted({round(min(max(m, 0), total - .05), 2) for m in momentos})
    modelo = (pathlib.Path(__file__).parent / "modelos" / modelo_html).read_text(encoding="utf-8")
    problemas, mp4 = [], None
    if "?" in ficha["gancho"]:
        problemas.append("gancho em pergunta: troque por uma cena que a pessoa reconhece (decisão de 30/12/2026)")
    if total > 22:
        problemas.append(f"Reel com {total:.0f} s: corte mensagens (alvo: até 18 s)")
    parcial = saida.parent / (saida.name + ".tmp.mp4")
    with tempfile.TemporaryDirectory(prefix="gerador-", ignore_cleanup_errors=True) as tmp_, comum.abrir_playwright() as p:
        tmp = pathlib.Path(tmp_)
        br, pg = comum.abrir(p, 1080, 1920)
        try:
            css = comum.css_fontes(pg, lambda f: comum.rel_de(html_path.parent, f))
            html_path.write_text(modelo.replace("/*FONTES*/", css).replace("/*DADOS*/", json.dumps(dados, ensure_ascii=False).replace("</", "<\\/")), encoding="utf-8")
            pg.goto(html_path.as_uri())
            pg.wait_for_load_state("networkidle")
            pg.evaluate("document.fonts.ready")
            pg.evaluate("window.ready()")
            problemas += [f"arquivo não carregou: {f}" for f in pg.evaluate(comum.JS_IMAGENS)]
            imgs = []
            for t in momentos:
                pg.evaluate(f"seek({t})")
                problemas += [f"{t:.1f}s: {x}" for x in pg.evaluate(js_checar)]
                f = tmp / f"q{t:05.2f}.jpg"
                pg.screenshot(path=str(f), type="jpeg", quality=80)
                imgs.append(f)
            previa = comum.folha_previa(imgs, saida.parent / (saida.name + "-previa.jpg"), 260, [f"{t:.1f}s" for t in momentos])
            if not so_previa:
                audio = tmp / "sons.wav"
                _audio(audio, total, sons, teclas)
                ff = subprocess.Popen([ff_exe, "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-",
                                       "-i", str(audio), "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv420p",
                                       "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(parcial)], stdin=subprocess.PIPE)
                try:
                    for i in range(int(round(total * FPS))):
                        pg.evaluate(f"seek({i / FPS})")
                        ff.stdin.write(pg.screenshot(type="jpeg", quality=92))
                    ff.stdin.close()
                except OSError:
                    pass
                if ff.wait() != 0:
                    raise ErroAmbiente(f"ffmpeg falhou ao montar o vídeo (código {ff.returncode}; mensagem dele acima)")
                mp4 = saida.with_suffix(".mp4")
                os.replace(parcial, mp4)
        finally:
            br.close()
            parcial.unlink(missing_ok=True)
    return {"html": html_path, "mp4": mp4, "previa": previa, "duracao": total, "problemas": list(dict.fromkeys(problemas)), "avisos": avisos}
