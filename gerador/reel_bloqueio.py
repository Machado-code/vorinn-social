"""Reel "bloqueio": o celular no criado-mudo, filmado de cima, vibrando com as mensagens da manhã do evento.

Terceiro cenário do rodízio (11/01/2027). No fim a pessoa vira o celular para baixo e entra a cena da solução.
A gravação e os sons são os do reel_conversa. Guia dos campos: gerador/README.md."""
from . import comum, solucao
from .comum import ErroFicha
from .reel_conversa import FUNDOS, gravar

JS_CHECAR = """() => { const p = [];
  document.querySelectorAll('#hook span').forEach(e => { if (e.offsetWidth > 960) p.push('linha do gancho larga demais: quebre com \\\\n'); });
  document.querySelectorAll('.n p').forEach(e => { if (e.offsetWidth > 660) p.push('mensagem longa demais: ' + e.textContent); });
  document.querySelectorAll('.n b').forEach(e => { if (e.offsetWidth > 540) p.push('nome longo demais: ' + e.textContent); });
  """ + solucao.JS_CHECAR + """
  return p; }"""


def montar(ficha, html_dir):
    for campo in ("gancho", "dia", "hora", "notificacoes", "alerta", "fecho"):
        if not ficha.get(campo):
            raise ErroFicha(f"falta o campo {campo}")
    texto = comum.exigir_texto
    textos = [("gancho", texto(ficha["gancho"], "gancho")), ("dia", texto(ficha["dia"], "dia"))]
    ns, itens, vibra, sons, t, hora = ficha["notificacoes"], [], [], [], .25, texto(ficha["hora"], "hora (entre aspas)")
    if not isinstance(ns, list) or not 3 <= len(ns) <= 10:
        raise ErroFicha("notificacoes: lista com 3 a 10 itens {de, texto, hora, foto, tipo, antes, pausa}")
    inicio = hora
    for i, m in enumerate(ns):
        onde = f"notificacoes[{i + 1}]"
        if not isinstance(m, dict) or not m.get("de") or not m.get("texto"):
            raise ErroFicha(f"{onde}: precisa de de e texto")
        if m.get("foto", "sem-foto") not in FUNDOS or m.get("tipo", "mensagem") not in ("mensagem", "chamada"):
            raise ErroFicha(f"{onde}: foto: {', '.join(FUNDOS)}; tipo: mensagem ou chamada")
        if m.get("pausa") is not None and not comum.numero(m["pausa"]):
            raise ErroFicha(f"{onde}.pausa: segundos, em número")
        textos += [(onde, texto(m["de"], onde)), (onde, texto(m["texto"], onde))]
        hora = texto(m["hora"], f"{onde}.hora (entre aspas)") if m.get("hora") else hora
        if m.get("antes"):
            quando = -9
        else:
            t += m["pausa"] if m.get("pausa") is not None else .8 + .016 * len(m["texto"])
            quando = round(t, 3)
            vibra.append(quando)
            sons.append((t, "vibra"))
        itens.append({"t": quando, "de": m["de"], "x": m["texto"], "h": hora, "tipo": m.get("tipo", "mensagem"), "fundo": FUNDOS[m.get("foto", "sem-foto")]})
    a = ficha["alerta"]
    if not isinstance(a, dict) or not all(a.get(k) for k in ("titulo", "texto", "botao")):
        raise ErroFicha("alerta: {titulo: ..., texto: ..., botao: ...}")
    textos += [("alerta", texto(a["titulo"], "alerta")), ("alerta", texto(a["texto"], "alerta"))]
    alerta = round(t + 1.25, 2)
    vira = round(alerta + 1.5, 2)
    fim = round(vira + .46 + .4, 2)
    sons += [(alerta, "aviso"), (vira + .43, "tampa"), (fim + .25, "chega")]
    sol, marcos, total = solucao.montar(ficha, html_dir, textos, fim)
    if ficha.get("legenda"):
        textos.append(("legenda", ficha["legenda"]))
    return ({"gancho": [comum.esc(x) for x in ficha["gancho"].strip().split("\n")], "dia": ficha["dia"], "hora": inicio, "bateria": int(ficha.get("bateria", 10)),
             "itens": itens, "vibra": vibra, "alerta": {**{k: a[k] for k in ("titulo", "texto", "botao")}, "t": alerta}, "vira": vira, "fecha": fim,
             "madeira": comum.rel_de(html_dir, comum.ASSETS / "cenas" / "madeira.jpg"), "marcos": [alerta + .6, vira + .16, vira + .6] + marcos,
             "fim": fim, "total": total, "solucao": sol}, sons, [], textos)


def gerar(ficha_path, ficha, so_previa=False, quadros=None):
    return gravar(ficha_path, ficha, montar, "reel_bloqueio.html", JS_CHECAR, so_previa, quadros, crf=24)
