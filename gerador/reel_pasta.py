"""Reel "pasta": alguém filma com o celular a tela do notebook, com a pasta do evento se enchendo de versões da escala.

Refeito em 30/12/2026: o Matheus achou a primeira versão (janela desenhada, chapada) amadora. A tela agora é
"filmada": perspectiva, mão, reflexo e grão. A solução vem em outra cena (o notebook fecha e entra o fundo claro):
com o Unnar no mesmo notebook, ela parecia parte do problema. A gravação e os sons
são os do reel_conversa. Guia dos campos: gerador/README.md."""
from . import comum
from .comum import ErroFicha
from .reel_conversa import FUNDOS, _teclas, gravar, montar_fecho

LINHA, TOPO = 62, 196 + 78 + 84 + 80 + 58   # altura da linha e começo da lista, em pixels da tela do notebook

JS_CHECAR = """() => { const p = [], b = e => e.getBoundingClientRect();
  document.querySelectorAll('#hook span, #sol h1').forEach(e => { if (b(e).width > 960) p.push('linha de texto larga demais: quebre com \\\\n'); });
  document.querySelectorAll('.f').forEach(e => { const n = e.querySelector('.n'); if (n.scrollWidth > 532 && !e.classList.contains('ed')) p.push('nome de arquivo longo demais: ' + n.textContent); });
  if (document.getElementById('leg').scrollHeight > 80) p.push('texto de passo com mais de uma linha');
  if (!document.fonts.check('30px Selawik')) p.push('fonte Selawik não carregou');
  return p; }"""


def montar(ficha, html_dir):
    for campo in ("gancho", "pasta", "dia", "arquivos", "aviso", "toast", "fecho"):
        if not ficha.get(campo):
            raise ErroFicha(f"falta o campo {campo}")
    texto = comum.exigir_texto
    textos = [("gancho", texto(ficha["gancho"], "gancho")), ("pasta", texto(ficha["pasta"], "pasta"))]
    arqs = ficha["arquivos"]
    if not isinstance(arqs, list) or not 4 <= len(arqs) <= 10:
        raise ErroFicha("arquivos: lista com 4 a 10 itens {nome, quando, digita}")
    itens, sons, teclas, t = [], [], [], .35
    for i, a in enumerate(arqs):
        onde = f"arquivos[{i + 1}]"
        if not isinstance(a, dict) or not a.get("nome") or not a.get("quando"):
            raise ErroFicha(f"{onde}: precisa de nome e quando")
        nome = texto(a["nome"], onde)
        textos.append((onde, nome))
        item = {"nome": nome, "quando": texto(a["quando"], onde), "hora": a["quando"].split()[-1], "t": -9}
        if a.get("digita"):
            if not i or not nome.endswith(".xlsx"):
                raise ErroFicha(f"{onde}: digita vale do 2º arquivo em diante, com nome .xlsx")
            base = nome[:-5]
            item.update(t=round(t, 3), copia=itens[-1]["nome"][:-5] + " - Copia.xlsx", base=base, f2=round(t + .3, 3))
            item["teclas"] = _teclas(base, t + .5)
            teclas += [t - .02] + item["teclas"] + [item["teclas"][-1] + .16]
            item["fim"] = round(item["teclas"][-1] + .18, 3)
            t = item["fim"] + .45
        elif any("copia" in x for x in itens):
            raise ErroFicha(f"{onde}: os arquivos com digita vêm por último")
        itens.append(item)
    if itens[-1]["t"] < 0:
        raise ErroFicha("arquivos: pelo menos o último com digita: true")
    av, to = ficha["aviso"], ficha["toast"]
    if not isinstance(av, dict) or not all(av.get(k) for k in ("titulo", "texto", "botoes")):
        raise ErroFicha("aviso: {titulo: ..., texto: ..., botoes: [..., ...]}")
    if not isinstance(to, dict) or not to.get("de") or not to.get("texto") or to.get("foto", "flor") not in FUNDOS:
        raise ErroFicha(f"toast: {{de: ..., texto: ..., foto: {'|'.join(FUNDOS)}}}")
    textos += [("aviso", texto(av["titulo"], "aviso")), ("aviso", texto(av["texto"], "aviso")), ("toast", texto(to["texto"], "toast"))]
    y = lambda n: TOPO + LINHA * n + 34
    ult, t = len(itens) - 1, t - .3
    clique = round(t + 1.45, 2)
    abre = round(clique + .3, 2)
    chega = round(abre + 1.75, 2)
    fecha = round(chega + 2.3, 2)
    fim = round(fecha + .42, 2)
    # o cursor hesita entre as versões antes de abrir a última
    cursor = [[0, 905, y(ult) + 120], [t, 890, y(ult) + 135], [t + .42, 700, y(ult - 3) + 5], [t + .55, 700, y(ult - 3) + 5],
              [t + .9, 640, y(ult - 1) - 3], [t + 1.0, 640, y(ult - 1) - 3], [clique - .12, 610, y(ult) + 4], [clique + .5, 612, y(ult) + 6],
              [abre + 1.1, 850, 1000], [fim, 862, 1006]]
    sons += [(clique - .02, "clique"), (abre, "aviso"), (chega, "banner"), (fim - .06, "tampa"), (fim + .25, "chega")]
    camera = [[0, 650, 830, .9], [1.7, 742, 872, 1.13], [t, 748, 890, 1.16], [abre, 700, 880, 1.12], [abre + .9, 655, 870, 1.08], [chega + .22, 657, 872, 1.08],
              [chega + .85, 1890, 1090, 1.08], [fecha, 1900, 1100, 1.13], [fim, 1800, 1250, .98]]
    fecho = montar_fecho(ficha, html_dir, textos)
    passos, area = [], lambda v: isinstance(v, list) and len(v) == 4 and all(comum.numero(x) for x in v)
    for i, p in enumerate(ficha["fecho"].get("passos") or []):
        if not isinstance(p, dict) or not area(p.get("area")) or not area(p.get("enquadra")):
            raise ErroFicha(f"fecho.passos[{i + 1}]: {{texto, area: [x, y, w, h], enquadra: [x, y, w, h]}} em pixels da imagem")
        textos.append((f"fecho.passos[{i + 1}]", texto(p.get("texto"), f"fecho.passos[{i + 1}].texto")))
        passos.append({"t": round(fim + 1.6 + 1.9 * i, 2), "texto": p["texto"], "area": p["area"], "enquadra": p["enquadra"]})
    if not passos or not fecho["fecho"]["corte"]:
        raise ErroFicha("fecho: precisa de tela.corte e de passos")
    if ficha.get("legenda"):
        textos.append(("legenda", ficha["legenda"]))
    return ({"gancho": [comum.esc(x) for x in ficha["gancho"].strip().split("\n")], "pasta": ficha["pasta"], "dia": texto(ficha["dia"], "dia"),
             "itens": itens, "clique": clique, "aviso": {"titulo": av["titulo"], "texto": av["texto"], "botoes": av["botoes"], "t": abre},
             "toast": {"de": to["de"], "texto": to["texto"], "fundo": FUNDOS[to.get("foto", "flor")], "t": chega},
             "cursor": cursor, "camera": camera, "fecha": fecha, "passos": passos,
             "marcos": [abre + .8, chega + 1.5, fecha + .25, fim + .9] + [p["t"] + .8 for p in passos], "fim": fim, "total": round(passos[-1]["t"] + 2.5, 2), **fecho},
            sons, teclas, textos)


def gerar(ficha_path, ficha, so_previa=False, quadros=None):
    return gravar(ficha_path, ficha, montar, "reel_pasta.html", JS_CHECAR, so_previa, quadros, crf=25)   # o grão pesa: 19 dava 22 MB
