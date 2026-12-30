"""Reel "pasta": a tela de um computador com a pasta do evento se enchendo de versões do mesmo arquivo.

Segundo cenário do rodízio de janeiro/2027 (o formato não se repete na mesma semana). O fecho, a gravação e os sons
são os do reel_conversa. Guia dos campos: gerador/README.md."""
from . import comum
from .comum import ErroFicha
from .reel_conversa import _teclas, gravar, montar_fecho

JS_CHECAR = """() => { const p = [], b = e => e.getBoundingClientRect();
  if (getComputedStyle(document.getElementById('fim')).opacity == '1') {
    if (b(document.getElementById('logo')).bottom > 1500) p.push('o fecho passou da área segura (1500 px)');
    return p; }
  document.querySelectorAll('#hook span').forEach(e => { if (b(e).width > 960) p.push('linha do gancho larga demais'); });
  document.querySelectorAll('.f').forEach(e => { if (b(e.querySelector('.n')).right > b(e.querySelector('small')).left - 6) p.push('nome de arquivo longo demais: ' + e.querySelector('.n').textContent); });
  return p; }"""


def montar(ficha, html_dir):
    for campo in ("gancho", "pasta", "arquivos", "aviso", "fecho"):
        if not ficha.get(campo):
            raise ErroFicha(f"falta o campo {campo}")
    texto = comum.exigir_texto
    textos = [("gancho", texto(ficha["gancho"], "gancho")), ("pasta", texto(ficha["pasta"], "pasta"))]
    arqs = ficha["arquivos"]
    if not isinstance(arqs, list) or not 3 <= len(arqs) <= 9:
        raise ErroFicha("arquivos: lista com 3 a 9 itens {nome, quando, hora, digita}")
    itens, sons, teclas, t = [], [], [], 0.0
    for i, a in enumerate(arqs):
        onde = f"arquivos[{i + 1}]"
        if not isinstance(a, dict) or not a.get("nome") or not a.get("quando"):
            raise ErroFicha(f"{onde}: precisa de nome e quando")
        textos.append((onde, texto(a["nome"], onde)))
        item = {"nome": a["nome"], "quando": texto(a["quando"], onde), "hora": a["quando"].split()[-1], "t": -9}
        if i:
            t += .55 if i == 1 else (.8 if not a.get("digita") else .65)
            item["t"] = round(t, 3)
            sons.append((t, "clique"))
            if a.get("digita"):
                item["teclas"] = _teclas(a["nome"], t + .15)
                teclas += item["teclas"]
                t = item["teclas"][-1] + .2
                item["fim"] = round(t, 3)
        itens.append(item)
    av = ficha["aviso"]
    if not isinstance(av, dict) or not all(av.get(k) for k in ("titulo", "texto", "botoes")):
        raise ErroFicha("aviso: {titulo: ..., texto: ..., botoes: [..., ...]}")
    textos += [("aviso", texto(av["titulo"], "aviso")), ("aviso", texto(av["texto"], "aviso"))]
    ult = 510 + 84 + 70 + 92 * (len(itens) - 1) + 40
    clique = round(t + 1.25, 2)
    abre = round(clique + .35, 2)
    sons += [(clique, "clique"), (abre, "aviso")]
    cursor = [[0, 820, 1330], [t, 820, 1330], [t + .5, 520, ult - 184], [t + .7, 520, ult - 184], [clique - .1, 470, ult],
              [abre + .5, 470, ult], [abre + 1.2, 640, 1190]]
    fecho = montar_fecho(ficha, html_dir, textos)
    if ficha.get("legenda"):
        textos.append(("legenda", ficha["legenda"]))
    fim = round(abre + 2.3, 2)
    return ({"gancho": [comum.esc(x) for x in ficha["gancho"].strip().split("\n")], "pasta": ficha["pasta"], "itens": itens, "clique": clique,
             "aviso": {"titulo": av["titulo"], "texto": av["texto"], "botoes": av["botoes"], "t": abre}, "cursor": cursor, "marcos": [abre + .6],
             "fim": fim, "total": round(fim + 2.9, 2), **fecho}, sons, teclas, textos)


def gerar(ficha_path, ficha, so_previa=False, quadros=None):
    return gravar(ficha_path, ficha, montar, "reel_pasta.html", JS_CHECAR, so_previa, quadros)
