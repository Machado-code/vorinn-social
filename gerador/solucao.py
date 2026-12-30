"""Cena da solução, igual em todos os Reels de cena: corta do problema para um fundo claro e mostra a tela real do
Unnar, um trecho de cada vez. Separada do problema de propósito: no mesmo cenário, ela parecia parte da bagunça
(Matheus, 30/12/2026). Os modelos trazem os marcadores /*SOLUCAO_CSS*/, <!--SOLUCAO--> e /*SOLUCAO_JS*/ e
chamam solucao(t) no seek."""
from . import comum
from .comum import ErroFicha

ANTES, POR_PASSO, RESPIRO = 1.6, 1.9, 2.5   # segundos: título sozinho, entre passos e depois do último

CSS = """#sol{position:absolute;inset:0;z-index:20;visibility:hidden;background:radial-gradient(circle at 88% 4%,#ecd9a8,transparent 46%),#F5EFE3;color:#1A1720;font-family:Inter}
#sol h1{position:absolute;left:70px;top:290px;font-size:88px;line-height:1.1;font-weight:800;letter-spacing:-3px;white-space:nowrap}#sol h1 em{font-family:Gelasio,serif;font-style:italic;font-weight:600;color:#94690F;letter-spacing:-.5px}
#jan{position:absolute;left:50px;top:560px;width:980px;height:600px;border-radius:30px;overflow:hidden;background:#131218;box-shadow:0 40px 90px #3c280a4d}#jan img{position:absolute;left:0;top:0;max-width:none;transform-origin:0 0;filter:brightness(1.3)}
#mar{position:absolute;border:6px solid #E0B84A;border-radius:22px;box-shadow:0 0 0 2000px #0b0a0f8c}
#leg{position:absolute;left:0;right:0;top:1206px;text-align:center;font-size:54px;font-weight:750;letter-spacing:-1.6px;line-height:1.2}
#rod{position:absolute;left:0;right:0;top:1322px;text-align:center;font-size:26px;color:#6F6777}#rod img{height:62px;display:block;margin:0 auto 14px}"""

HTML = """<div id="sol"><h1></h1><div id="jan"><div id="mar"></div></div><div id="leg"></div><div id="rod"><img><span></span></div></div>"""

JS = """window.solucao=(()=>{
 const S=D.solucao,g=i=>document.getElementById(i),sol=g('sol'),h1=sol.querySelector('h1'),jan=g('jan'),m=g('mar'),leg=g('leg');
 const c1=x=>Math.max(0,Math.min(1,x)),sai=x=>1-Math.pow(1-c1(x),3),vai=x=>{x=c1(x);return x*x*x*(x*(6*x-15)+10)};
 h1.innerHTML=S.titulo;sol.querySelector('#rod img').src=S.logo;sol.querySelector('#rod span').textContent=S.nota;
 const I=S.telas.map(src=>{const e=new Image();e.src=src;jan.insertBefore(e,m);return e});
 const enq=a=>[a[0]+a[2]/2,a[1]+a[3]/2,Math.min(980/a[2],600/a[3])];
 // câmera de cada tela: começa aberta e chega em cada passo; tela nova entra 0,45 s antes do passo
 const K=S.telas.map(()=>[]);K[0].push([D.fim,...enq(S.corte)]);
 S.passos.forEach(p=>{const k=K[p.tela],e=enq(p.enquadra);k.push(k.length?[p.t-.45,...k[k.length-1].slice(1)]:[p.t-.45,e[0],e[1],e[2]*.9]);k.push([p.t+.1,...e])});
 return t=>{const on=t>=D.fim;sol.style.visibility=on?'visible':'hidden';if(!on)return;
  let v=0;S.passos.forEach(p=>{if(t>=p.t-.45)v=p.tela});
  const P=K[v];let c=P[0].slice(1);for(let i=1;i<P.length;i++){const a=P[i-1],b=P[i];if(t>=a[0]){const k=vai((t-a[0])/(b[0]-a[0]));c=a.slice(1).map((x,j)=>x+(b[j+1]-x)*k)}}
  const [x,y,k]=c;I.forEach((e,i)=>{e.style.visibility=i==v?'inherit':'hidden'});I[v].style.transform=`translate(${490-x*k}px,${300-y*k}px) scale(${k})`;
  const p=S.passos.filter(p=>t>=p.t).pop(),vale=p&&p.tela==v;m.style.visibility=vale?'inherit':'hidden';leg.textContent=p?p.texto:'';
  if(vale){const [a,b,w,h]=p.area;Object.assign(m.style,{left:490+(a-x)*k+'px',top:300+(b-y)*k+'px',width:w*k+'px',height:h*k+'px',opacity:c1((t-p.t)/.18)});leg.style.transform=`translateY(${(1-sai((t-p.t)/.25))*18}px)`}
  const e=sai((t-D.fim)/.35);h1.style.transform=`translateY(${(1-e)*26}px)`;jan.style.transform=`translateY(${(1-e)*60}px)`}
})();"""

# conferência comum aos modelos (corre dentro do JS_CHECAR de cada um)
JS_CHECAR = """{ const s = document.getElementById('sol'), r = e => s.querySelector(e);
  if (getComputedStyle(s).visibility == 'visible') {
    if (r('h1').getBoundingClientRect().right > 1030) p.push('título da solução largo demais: quebre com \\\\n');
    if (r('h1').scrollHeight > 230) p.push('título da solução com mais de 2 linhas');
    if (r('#leg').scrollHeight > 80) p.push('texto de passo com mais de uma linha'); } }"""


def montar(ficha, html_dir, textos, fim):
    """Devolve (dados da cena, instantes para conferir, duração total)."""
    f, texto = ficha["fecho"], comum.exigir_texto
    tela = f.get("tela") if isinstance(f, dict) else None
    area = lambda v: isinstance(v, list) and len(v) == 4 and all(comum.numero(x) for x in v)
    if not (isinstance(f, dict) and f.get("titulo") and isinstance(tela, dict) and tela.get("arquivo") and area(tela.get("corte"))):
        raise ErroFicha("fecho: {titulo: ..., tela: {arquivo: ..., corte: [x, y, w, h]}, passos: [...]}")
    if not isinstance(f.get("passos"), list) or not f["passos"]:
        raise ErroFicha("fecho.passos: lista de {texto, area, enquadra, tela}; pelo menos um, dizendo o que o Unnar resolve")
    nota = f.get("nota", "Tela real do Unnar, com dados de exemplo.")
    textos += [("fecho", texto(f["titulo"], "fecho.titulo")), ("fecho", texto(nota, "fecho.nota"))]
    url = lambda arq: comum.rel_de(html_dir, comum.caminho_asset(arq))
    telas, passos = [url(tela["arquivo"])], []
    for i, p in enumerate(f["passos"]):
        onde = f"fecho.passos[{i + 1}]"
        if not isinstance(p, dict) or not area(p.get("area")) or not area(p.get("enquadra")):
            raise ErroFicha(f"{onde}: {{texto, area: [x, y, w, h], enquadra: [x, y, w, h]}} em pixels da imagem")
        textos.append((onde, texto(p.get("texto"), f"{onde}.texto")))
        if p.get("tela") and url(p["tela"]) not in telas:
            telas.append(url(p["tela"]))
        passos.append({"t": round(fim + ANTES + POR_PASSO * i, 2), "texto": p["texto"], "area": p["area"], "enquadra": p["enquadra"],
                       "tela": telas.index(url(p["tela"])) if p.get("tela") else (passos[-1]["tela"] if passos else 0)})
    dados = {"titulo": comum.marcar(f["titulo"].strip(), "<em>", "</em>").replace("\n", "<br>"), "nota": nota, "corte": tela["corte"],
             "telas": telas, "passos": passos, "logo": comum.rel_de(html_dir, comum.ASSETS / "marca" / "unnar-horizontal-fundo-claro.svg")}
    return dados, [round(fim + .9, 2)] + [round(p["t"] + .8, 2) for p in passos], round(passos[-1]["t"] + RESPIRO, 2)
