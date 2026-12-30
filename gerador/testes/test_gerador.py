"""Testes rápidos do gerador, sem navegador e sem ffmpeg (só unittest, da biblioteca padrão).

Rodar na raiz do repositório:
    python -B -m unittest discover -s gerador/testes
"""
import contextlib
import io
import os
import pathlib
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True
RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

import yaml  # noqa: E402

from gerador import __main__ as cli  # noqa: E402
from gerador import comum, reel_bloqueio, reel_conversa, reel_mesa, reel_pasta  # noqa: E402
from gerador.comum import ErroAmbiente, ErroFicha  # noqa: E402

PORTAL = "assets/unnar/gravacoes/portal-05-aviso-de-escala-no-sino.mp4"    # 1080x1920
PAINEL = "assets/unnar/gravacoes/painel-07-evento-aberto.mp4"             # 1920x1080
PNG = "assets/unnar/gravacoes/painel-08-despesas-recorte-cartao.png"

_TMP = None


def setUpModule():
    global _TMP
    _TMP = tempfile.TemporaryDirectory(prefix="teste-gerador-", ignore_cleanup_errors=True)


def tearDownModule():
    _TMP.cleanup()


def pasta():
    """Pasta temporária deste teste (apagada no fim do módulo)."""
    return pathlib.Path(tempfile.mkdtemp(dir=_TMP.name))


def ficha_reel(**tela):
    f = {"tipo": "reel-mesa", "gancho": "Quem trabalha no *sábado*?",
         "pecas": [{"nome": "Escala", "icone": "calendario", "frase": "Monte a *escala*"}],
         "tela": {"arquivo": PORTAL, "formato": "cartao", "corte": [120, 330, 840, 735], "frases": ["a equipe vê no *sino*"]}}
    f["tela"].update(tela)
    for k in [k for k, v in tela.items() if v is None]:
        del f["tela"][k]
    return f


def montar(f):
    return reel_mesa.montar(f, RAIZ / "reels" / "2026-12" / "teste.yaml", RAIZ / "reels" / "2026-12")


# ------------------------------------------------------------------ MP4 sintético para o tamanho_video
def caixa(tipo, corpo):
    return struct.pack(">I4s", 8 + len(corpo), tipo) + corpo


def caixa64(tipo, corpo):
    return struct.pack(">I4sQ", 1, tipo, 16 + len(corpo)) + corpo


def tkhd(w, h, versao=0):
    meio = bytes(20) if versao == 0 else bytes(32)          # datas, id da trilha, reservado, duração
    return caixa(b"tkhd", bytes([versao, 0, 0, 7]) + meio + bytes(16) + bytes(36) + struct.pack(">II", w << 16, h << 16))


def mp4(*caixas_):
    p = pasta() / "x.mp4"
    p.write_bytes(b"".join(caixas_))
    return p


FTYP = caixa(b"ftyp", b"isom\0\0\2\0isomiso2mp41")


class TamanhoVideo(unittest.TestCase):
    def test_gravacoes_reais(self):
        self.assertEqual(comum.tamanho_video(RAIZ / PORTAL), (1080, 1920))
        self.assertEqual(comum.tamanho_video(RAIZ / PAINEL), (1920, 1080))

    def test_png_e_inexistente_dao_none(self):
        self.assertIsNone(comum.tamanho_video(RAIZ / PNG))
        self.assertIsNone(comum.tamanho_video(RAIZ / "assets" / "nao-existe.mp4"))

    def test_pula_a_trilha_de_audio(self):
        moov = caixa(b"moov", caixa(b"mvhd", bytes(100)) + caixa(b"trak", tkhd(0, 0)) + caixa(b"trak", tkhd(640, 360)))
        self.assertEqual(comum.tamanho_video(mp4(FTYP, caixa(b"mdat", bytes(50)), moov)), (640, 360))

    def test_tkhd_versao_1(self):
        moov = caixa(b"moov", caixa(b"trak", tkhd(1280, 720, versao=1)))
        self.assertEqual(comum.tamanho_video(mp4(FTYP, moov)), (1280, 720))

    def test_caixa_de_64_bits_antes_do_moov(self):
        moov = caixa(b"moov", caixa(b"trak", tkhd(720, 1280)))
        self.assertEqual(comum.tamanho_video(mp4(FTYP, caixa64(b"mdat", bytes(40)), moov)), (720, 1280))

    def test_moov_com_tamanho_zero_vai_ate_o_fim(self):
        corpo = caixa(b"trak", tkhd(800, 600))
        self.assertEqual(comum.tamanho_video(mp4(FTYP, struct.pack(">I4s", 0, b"moov") + corpo)), (800, 600))

    def test_arquivo_cortado_da_none(self):
        moov = caixa(b"moov", caixa(b"trak", tkhd(640, 360)))
        inteiro = FTYP + moov
        self.assertIsNone(comum.tamanho_video(mp4(inteiro[:-6])))

    def test_caixa_com_tamanho_invalido_para(self):
        self.assertIsNone(comum.tamanho_video(mp4(FTYP, struct.pack(">I4s", 3, b"moov") + bytes(40))))


# ------------------------------------------------------------------ caminhos
class CaminhoSaida(unittest.TestCase):
    ficha = pathlib.Path("C:/x/reels/reel-09.yaml")

    def test_sem_valor_usa_o_nome_da_ficha(self):
        self.assertEqual(comum.caminho_saida(None, self.ficha), self.ficha.with_suffix(""))
        self.assertEqual(comum.caminho_saida("", self.ficha), self.ficha.with_suffix(""))

    def test_relativo_a_raiz(self):
        self.assertEqual(comum.caminho_saida("posts/2026-12/x", self.ficha), comum.ROOT / "posts/2026-12/x")

    def test_absoluto_fica(self):
        alvo = pathlib.Path(tempfile.gettempdir(), "teste", "x").resolve()
        self.assertEqual(comum.caminho_saida(str(alvo), self.ficha), alvo)

    @unittest.skipUnless(os.name == "nt", "regra só do Windows")
    def test_tmp_no_windows_vai_para_a_pasta_temporaria(self):
        tmp = pathlib.Path(tempfile.gettempdir())
        self.assertEqual(comum.caminho_saida("/tmp/gerador-exemplo/conheca", self.ficha), tmp / "gerador-exemplo" / "conheca")
        self.assertEqual(comum.caminho_saida("\\tmp\\a", self.ficha), tmp / "a")
        self.assertEqual(comum.caminho_saida("/tmp", self.ficha), tmp)
        self.assertNotEqual(comum.caminho_saida("/tmpx/a", self.ficha).parent.parent, tmp)

    @unittest.skipIf(os.name == "nt", "no Linux /tmp é absoluto")
    def test_tmp_no_linux_fica(self):
        self.assertEqual(comum.caminho_saida("/tmp/a", self.ficha), pathlib.Path("/tmp/a"))


class RelDe(unittest.TestCase):
    def test_relativo_com_barra(self):
        self.assertEqual(comum.rel_de(comum.ROOT / "reels" / "2026-12", comum.ASSETS / "fonts" / "Inter-slnt-wght.ttf"),
                         "../../assets/fonts/Inter-slnt-wght.ttf")

    @unittest.skipUnless(os.name == "nt", "unidades só no Windows")
    def test_outra_unidade_vira_file_uri(self):
        r = comum.rel_de("C:/saida", "Q:/repo/assets/fonts/x.ttf")
        self.assertTrue(r.startswith("file:///Q:/"), r)
        self.assertTrue(r.endswith("/assets/fonts/x.ttf"), r)


# ------------------------------------------------------------------ texto
class Texto(unittest.TestCase):
    def test_palavras(self):
        self.assertEqual(comum.palavras("Quem trabalha no *sábado*?"),
                         [("Quem", False, False), ("trabalha", False, False), ("no", False, False),
                          ("sábado", True, False), ("?", False, True)])
        self.assertEqual(comum.palavras("o *mesmo painel* hoje"),
                         [("o", False, False), ("mesmo painel", True, False), ("hoje", False, False)])
        self.assertEqual(comum.palavras(""), [])
        self.assertEqual(comum.palavras("a   b"), [("a", False, False), ("b", False, False)])

    def test_marcar(self):
        self.assertEqual(comum.marcar("*Crie mais.*", "<em>", "</em>"), "<em>Crie mais.</em>")
        self.assertEqual(comum.marcar("**forte** e *leve*", "<i>", "</i>"), "<strong>forte</strong> e <i>leve</i>")
        self.assertEqual(comum.marcar("<b>x</b> & y", "<em>", "</em>"), "&lt;b&gt;x&lt;/b&gt; &amp; y")
        self.assertEqual(comum.marcar("sem marca", "<em>", "</em>"), "sem marca")


class Regras(unittest.TestCase):
    RUINS = {
        "tempo-real": "veja tudo em tempo real", "gps": "check-in com GPS", "prova-presenca": "a prova de presença",
        "comprovante": "anexe o comprovante", "reembolso": "peça o reembolso", "aprovacao-despesa": "aprovação da despesa",
        "notificacao": "notificação no celular", "app-de-loja": "baixe o app", "teste-gratis": "teste grátis por 7 dias",
        "orcamento": "gerar o orçamento", "gravacao": "veja a gravação", "endereco": "na Rua Augusta",
        "gancho-proibido": "comente QUERO que eu mando",
        "banco-proprio": "cada empresa tem o próprio banco de dados",
    }

    def test_cada_regra_pega_a_frase_ruim(self):
        self.assertEqual(sorted(self.RUINS), sorted(n for n, _, _ in comum.REGRAS))
        for nome, frase in self.RUINS.items():
            nomes = [a[3] for a in comum.conferir_texto([("t", frase)])]
            self.assertIn(nome, nomes, frase)

    def test_maiusculas_e_aceitas(self):
        self.assertEqual([a[3] for a in comum.conferir_texto([("t", "TEMPO REAL")])], ["tempo-real"])
        self.assertEqual(comum.conferir_texto([("t", "tempo real")], ["tempo-real"]), [])

    def test_textos_aprovados_passam(self):
        for nome in ("reel-02-mesa-de-controle", "reel-03-escala"):
            f = yaml.safe_load((RAIZ / "reels" / "2026-12" / f"{nome}.yaml").read_text(encoding="utf-8"))
            _, _, _, textos = montar(f)
            self.assertEqual(comum.conferir_texto(textos, f.get("regras_aceitas") or ()), [], nome)


class Bezier(unittest.TestCase):
    def ref(self, t, p1x, p1y, p2x, p2y, n=200000):
        best = min(range(n + 1), key=lambda i: abs(3 * (1 - i / n) ** 2 * (i / n) * p1x + 3 * (1 - i / n) * (i / n) ** 2 * p2x + (i / n) ** 3 - t))
        u = best / n
        return 3 * (1 - u) ** 2 * u * p1y + 3 * (1 - u) * u ** 2 * p2y + u ** 3

    def test_pontas_meio_e_linear(self):
        e = reel_mesa.EASE
        self.assertAlmostEqual(reel_mesa._bezier(0, *e), 0, places=4)
        self.assertAlmostEqual(reel_mesa._bezier(1, *e), 1, places=4)
        self.assertAlmostEqual(reel_mesa._bezier(0.5, *e), 0.5, places=4)
        for t in (0.1, 0.33, 0.8):
            self.assertAlmostEqual(reel_mesa._bezier(t, 0, 0, 1, 1), t, places=4)

    def test_valores_conferidos_por_busca(self):
        for t in (0.1, 0.25, 0.7, 0.9):
            self.assertAlmostEqual(reel_mesa._bezier(t, *reel_mesa.EASE), self.ref(t, *reel_mesa.EASE), places=3)

    def test_cresce(self):
        ys = [reel_mesa._bezier(i / 50, *reel_mesa.EASE) for i in range(51)]
        self.assertEqual(ys, sorted(ys))


# ------------------------------------------------------------------ ficha do Reel (sem navegador)
class FichaReel(unittest.TestCase):
    def assertErro(self, f, trecho):
        with self.assertRaises(ErroFicha) as c:
            montar(f)
        self.assertIn(trecho, str(c.exception))

    def test_reel_3_versionado(self):
        f = yaml.safe_load((RAIZ / "reels" / "2026-12" / "reel-03-escala.yaml").read_text(encoding="utf-8"))
        dados, tempos, _, _ = montar(f)
        k = 938 / 840
        self.assertEqual((dados["card"]["vw"], dados["card"]["vh"]), (round(1080 * k, 1), round(1920 * k, 1)))
        self.assertEqual(tempos["total"], 12.15)

    def test_video_deitado_usa_o_tamanho_real(self):
        dados, *_ = montar(ficha_reel(arquivo=PAINEL, corte=[0, 0, 1920, 1080]))
        self.assertEqual((dados["card"]["vw"], dados["card"]["vh"], dados["card"]["h"]), (938.0, 527.6, 530))

    def test_video_deitado_sem_corte(self):
        self.assertErro(ficha_reel(arquivo=PAINEL, corte=None), "passa do vídeo (1920x1080)")
        self.assertErro(ficha_reel(arquivo=PAINEL, corte=None), "informe tela.corte")

    def test_corte_mal_formado(self):
        for corte in ([120, 330, 840], "120,330,840,735", [0, 0, 0, 10], [0, 0, 10, -5], [0, "a", 10, 10], [0, True, 10, 10]):
            self.assertErro(ficha_reel(corte=corte), "tela.corte: [x, y, largura, altura]")

    def test_corte_fora_do_video_e_na_borda(self):
        montar(ficha_reel(corte=[0, 1000, 1080, 920]))          # encosta nas bordas: vale
        for corte in ([-1, 0, 100, 100], [0, -1, 100, 100], [1, 1000, 1080, 920], [0, 1001, 1080, 920]):
            self.assertErro(ficha_reel(corte=corte), "passa do vídeo (1080x1920)")
        with self.assertRaises(ErroFicha) as c:
            montar(ficha_reel(corte=[0, 1001, 1080, 920]))
        self.assertNotIn("informe tela.corte", str(c.exception))  # o corte veio da ficha

    def test_tamanho_que_nao_se_le_supoe_retrato(self):
        mov = pasta() / "tela.mov"
        mov.write_bytes(b"nao e um mov de verdade" * 10)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            dados, *_ = montar(ficha_reel(arquivo=str(mov)))
        self.assertIn("não li o tamanho", err.getvalue())
        self.assertEqual(dados["card"]["vw"], round(1080 * 938 / 840, 1))

    def test_gancho(self):
        for g in (None, "", "   ", 12):
            f = ficha_reel()
            f["gancho"] = g
            self.assertErro(f, "gancho:")

    def test_pecas(self):
        for pecas, trecho in (("Escala", "pecas: de 1 a 4"), ("abc", "pecas: de 1 a 4"), ([], "pecas: de 1 a 4"),
                              ([{"nome": "a"}] * 5, "pecas: de 1 a 4"),
                              (["Escala"], "pecas[0]: cada peça"), ([{"icone": "calendario"}], "pecas[0].nome"),
                              ([{"nome": "a"}, {"estado": "cai"}], "pecas[1].nome")):
            f = ficha_reel()
            f["pecas"] = pecas
            self.assertErro(f, trecho)
        f = ficha_reel()
        f["pecas"] = [{"nome": "Escala", "icone": "calendario"}, {"icone": "confirmado", "estado": "vazia"}]
        montar(f)  # peça vazia sem nome é permitida

    def test_tela(self):
        for tela in ("x.png", ["arquivo", "frases"]):
            f = ficha_reel()
            f["tela"] = tela
            self.assertErro(f, "tela.arquivo e tela.frases")
        self.assertErro(ficha_reel(frases="a equipe vê no *sino*"), "tela.frases: uma lista")
        self.assertErro(ficha_reel(destaques=[{"y": 1, "w": 2, "h": 3}]), "tela.destaques[0]")
        self.assertErro(ficha_reel(destaques=[{"x": 1, "y": 1, "w": "2", "h": 3}]), "tela.destaques[0]")

    def test_inicio_so_numero(self):
        """tela.inicio vai cru para o atributo data-from do <video>: texto com aspas abriria o atributo."""
        for inicio in ('0.3" data-injetado="sim', "1", True, -1, [1], None):
            f = ficha_reel()
            f["tela"]["inicio"] = inicio
            self.assertErro(f, "tela.inicio")
        for inicio in (0, 2.5):
            dados, *_ = montar(ficha_reel(inicio=inicio))
            self.assertEqual(dados["card"]["inicio"], inicio)
        dados, *_ = montar(ficha_reel())
        self.assertEqual(dados["card"]["inicio"], 0.3)  # padrão

    def test_tipos_errados_viram_erro_de_ficha(self):
        casos = [
            (ficha_reel(frases=[123]), "tela.frases[0]"),
            (ficha_reel(arquivo=["a.mp4"]), "tela.arquivo"),
            (ficha_reel(rotulo=["x"]), "tela.rotulo"),
            (ficha_reel(destaques={"x": 1}), "tela.destaques: uma lista"),
            (ficha_reel(destaques=[{"x": 1, "y": 1, "w": 2, "h": 3, "aos": "1"}]), "tela.destaques[0].aos"),
            (ficha_reel(destaques=[{"x": True, "y": 1, "w": 2, "h": 3}]), "tela.destaques[0]"),
            (ficha_reel(arquivo=str(RAIZ / "reels" / "2026-12" / "reel-03-escala.yaml")), "não é imagem"),
        ]
        f = ficha_reel()
        f["pecas"] = [{"nome": "Escala", "icone": "calendario", "frase": 42}]
        casos.append((f, "pecas[0].frase"))
        f = ficha_reel()
        f["pecas"] = [{"nome": "Escala", "icone": ["calendario"]}]
        casos.append((f, "pecas[0].icone"))
        casos.append((dict(ficha_reel(), fecho="Gerencie menos."), "fecho:"))
        casos.append((dict(ficha_reel(), fecho={"botao": 1}), "fecho.botao"))
        for f, trecho in casos:
            self.assertErro(f, trecho)

    def test_gerar_para_antes_do_navegador(self):
        f = ficha_reel()
        del f["gancho"]
        with mock.patch.object(comum, "abrir", side_effect=AssertionError("abriu o navegador")):
            with self.assertRaises(ErroFicha):
                reel_mesa.gerar(RAIZ / "reels" / "2026-12" / "teste.yaml", dict(f, saida=str(pasta() / "r")), so_previa=True)
            for campo, valor, trecho in (("legenda", ["a"], "legenda"), ("regras_aceitas", "gps", "regras_aceitas"),
                                         ("saida", 5, "saida")):
                with self.assertRaises(ErroFicha) as c:
                    reel_mesa.gerar(RAIZ / "reels" / "2026-12" / "teste.yaml", dict(ficha_reel(), **{campo: valor}), so_previa=True)
                self.assertIn(trecho, str(c.exception))
            with mock.patch.dict(os.environ, {"FFMPEG": str(pasta() / "nao-existe" / "ffmpeg.exe")}):
                with self.assertRaises(ErroAmbiente):
                    reel_mesa.gerar(RAIZ / "reels" / "2026-12" / "teste.yaml", dict(ficha_reel(), saida=str(pasta() / "r")))


# ------------------------------------------------------------------ Reel inteiro com navegador e processos falsos
JPEG = None


def _jpeg():
    global JPEG
    if JPEG is None:
        from PIL import Image
        b = io.BytesIO()
        Image.new("RGB", (108, 192), (20, 20, 24)).save(b, "JPEG")
        JPEG = b.getvalue()
    return JPEG


class PaginaFalsa:
    def goto(self, url): pass
    def wait_for_load_state(self, estado): pass

    def evaluate(self, js, arg=None):
        return [] if arg is not None or js in (comum.JS_IMAGENS, reel_mesa.JS_CHECAR) else None

    def screenshot(self, path=None, **_):
        if path:
            pathlib.Path(path).write_bytes(_jpeg())
        return _jpeg()


class NavegadorFalso:
    fechado = False

    def close(self):
        NavegadorFalso.fechado = True


class FfmpegFalso:
    """Popen falso do ffmpeg que monta o vídeo: aceita os quadros e sai com 0."""
    def __init__(self, *a, **k):
        self.stdin, self.returncode = io.BytesIO(), None

    def wait(self):
        self.returncode = 0
        return 0


class ReelSemNavegador(unittest.TestCase):
    """O caminho inteiro do Reel completo, com navegador, ffmpeg e trilha falsos: falhas viram ERRO NO AMBIENTE."""

    def rodar(self, codigos, saida):
        chamadas = []

        def run(cmd, **_):
            chamadas.append(cmd)
            if cmd[-1].endswith(".tmp.mp4"):
                pathlib.Path(cmd[-1]).write_bytes(b"parcial")  # a junção escreve antes de falhar
            return subprocess.CompletedProcess(cmd, codigos[len(chamadas) - 1])
        NavegadorFalso.fechado = False
        with mock.patch.object(comum, "abrir_playwright", lambda: contextlib.nullcontext(None)), \
                mock.patch.object(comum, "abrir", lambda p, w, h: (NavegadorFalso(), PaginaFalsa())), \
                mock.patch.object(comum, "ffmpeg", lambda: "ffmpeg"), \
                mock.patch.object(reel_mesa.subprocess, "Popen", FfmpegFalso), \
                mock.patch.object(reel_mesa.subprocess, "run", run):
            try:
                return reel_mesa.gerar(RAIZ / "reels" / "2026-12" / "teste.yaml", dict(ficha_reel(), saida=str(saida))), chamadas
            finally:
                self.assertTrue(NavegadorFalso.fechado, "o navegador não foi fechado")

    def test_tudo_certo(self):
        saida = pasta() / "r"
        r, chamadas = self.rodar([0, 0], saida)
        self.assertEqual(len(chamadas), 2)
        self.assertEqual(r["mp4"], saida.with_suffix(".mp4"))
        self.assertEqual(sorted(p.name for p in saida.parent.iterdir()), ["r-previa.jpg", "r.html", "r.mp4"])

    def test_trilha_falha(self):
        saida = pasta() / "r"
        with self.assertRaises(ErroAmbiente) as c:
            self.rodar([1], saida)
        self.assertIn("make_audio.py falhou", str(c.exception))
        self.assertFalse(saida.with_suffix(".mp4").exists())

    def test_juncao_falha_e_nao_sobra_parcial(self):
        saida = pasta() / "r"
        with self.assertRaises(ErroAmbiente) as c:
            self.rodar([0, 1], saida)
        self.assertIn("juntar o vídeo e a trilha", str(c.exception))
        self.assertEqual(sorted(p.name for p in saida.parent.iterdir()), ["r-previa.jpg", "r.html"])


# ------------------------------------------------------------------ carrossel (sem navegador)
class FichaCarrossel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from gerador import carrossel
        cls.c = carrossel

    def assertErro(self, slide, trecho):
        with self.assertRaises(ErroFicha) as e:
            self.c.miolo(slide, "u", 1)
        self.assertIn(trecho, str(e.exception))

    def test_miolo(self):
        for slide, trecho in (("texto solto", "slide 2: cada slide"), ({"tela": {"formato": "capa"}}, "tela precisa de arquivo"),
                              ({"tela": "x.png"}, "tela precisa de arquivo"), ({"subtitulo": "x"}, "bloco desconhecido 'subtitulo'")):
            self.assertErro(slide, trecho)

    def test_tipos_errados_viram_erro_de_ficha(self):
        for slide, trecho in (({"cta": {"sub": "link na bio"}}, "cta: {botao"), ({"cta": "Fale comigo"}, "cta: {botao"),
                              ({"cta": {"botao": 3}}, "cta.botao"),
                              ({"lista": "abc"}, "lista: precisa ser uma lista"), ({"passos": "abc"}, "passos: precisa ser uma lista"),
                              ({"cartoes": ["x"]}, "cartoes[0]: cada cartão"), ({"cartoes": [{"titulo": 1}]}, "cartoes[0].titulo"),
                              ({"lista": [{"titulo": 1}]}, "lista[0].titulo"), ({"lista": ["a", 2]}, "lista[1]"),
                              ({"texto": 3}, "slide 2: texto: precisa ser texto"), ({"texto": ["a", 3]}, "texto[1]"),
                              ({"titulo": 2026}, "titulo: precisa ser texto"), ({"tela": {"arquivo": ["a.png"]}}, "tela.arquivo")):
            self.assertErro(slide, trecho)

    def test_blocos_certos_passam(self):
        html = self.c.miolo({"selo": "a", "titulo": "b *c*", "texto": ["d", "e"], "lista": ["f", {"titulo": "g", "texto": "h"}],
                             "cartoes": [{"selo": "i", "titulo": "j"}], "passos": ["k"], "cta": {"botao": "l", "sub": "m"}}, "u", 0)
        for trecho in ("<h1", "<em>c</em>", ">k</div>", ">l</div>", ">m</div>"):
            self.assertIn(trecho, html)

    def test_gerar_para_antes_do_navegador(self):
        base = {"tipo": "carrossel", "marca": "u", "saida": str(pasta())}
        casos = [(dict(base, marca="x"), "marca"), (dict(base, slides=[]), "slides: de 1 a 10"),
                 (dict(base, slides=[{"selo": "a"}] * 11), "slides: de 1 a 10"), (dict(base, slides="abc"), "slides: de 1 a 10"),
                 (dict(base, slides=[{"selo": "a"}, {"selo": "b"}, {"tela": {}}]), "slide 3"),
                 (dict(base, slides=[{"selo": "a"}], legenda=["x"]), "legenda")]
        with mock.patch.object(comum, "abrir", side_effect=AssertionError("abriu o navegador")):
            for f, trecho in casos:
                with self.assertRaises(ErroFicha) as e:
                    self.c.gerar(RAIZ / "x.yaml", f, so_previa=True)
                self.assertIn(trecho, str(e.exception))


# ------------------------------------------------------------------ ambiente
class Ambiente(unittest.TestCase):
    def test_ffmpeg(self):
        with mock.patch.dict(os.environ, {"FFMPEG": str(pasta() / "nao-existe" / "ffmpeg.exe")}):
            self.assertRaises(ErroAmbiente, comum.ffmpeg)
        with mock.patch.dict(os.environ, {"FFMPEG": sys.executable}):  # FFMPEG manda, qualquer executável serve
            self.assertEqual(os.path.normcase(comum.ffmpeg()), os.path.normcase(sys.executable))
        with mock.patch.dict(os.environ, {"FFMPEG": "", "PATH": str(pasta())}):
            with self.assertRaises(ErroAmbiente) as e:
                comum.ffmpeg()
            self.assertIn("defina FFMPEG", str(e.exception))

    @unittest.skipUnless(shutil.which("ffmpeg"), "sem ffmpeg no PATH")
    def test_ffmpeg_do_path(self):
        with mock.patch.dict(os.environ, {"FFMPEG": ""}):
            self.assertEqual(comum.ffmpeg(), shutil.which("ffmpeg"))

    def test_chrome(self):
        vazio = str(pasta())
        com = pasta()
        exe = com / "Google" / "Chrome" / "Application" / "chrome.exe"
        exe.parent.mkdir(parents=True)
        exe.write_bytes(b"")
        with mock.patch.dict(os.environ, {"CHROME_PATH": str(com / "nao-existe.exe")}):
            self.assertRaises(ErroAmbiente, comum.chrome)
        with mock.patch.dict(os.environ, {"CHROME_PATH": str(exe)}):
            self.assertEqual(comum.chrome(), str(exe))
        sem = {"CHROME_PATH": "", "PROGRAMFILES": vazio, "PROGRAMFILES(X86)": vazio, "LOCALAPPDATA": vazio}
        with mock.patch.dict(os.environ, sem), mock.patch("os.path.isfile", lambda p: str(p).startswith((vazio, str(com)))
                                                           and os.path.exists(p)):
            self.assertIsNone(comum.chrome())
            for var in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
                with mock.patch.dict(os.environ, {var: str(com)}):
                    self.assertEqual(os.path.normcase(comum.chrome()), os.path.normcase(str(exe)), var)

    def test_driver_do_playwright_que_nao_sobe(self):
        class Gerente:
            saiu = False

            def __enter__(self):
                raise Exception("Connection closed while reading from the driver")

            def __exit__(self, *a):
                Gerente.saiu = True
        with mock.patch("playwright.sync_api.sync_playwright", Gerente):
            with self.assertRaises(ErroAmbiente) as c:
                with comum.abrir_playwright():
                    self.fail("entrou no with sem driver")
        self.assertIn("driver do Playwright não subiu", str(c.exception))
        self.assertIn("Connection closed", str(c.exception))

    def test_erro_dentro_do_with_passa_como_esta_e_fecha(self):
        class Gerente:
            saiu = None

            def __enter__(self):
                return "p"

            def __exit__(self, *a):
                Gerente.saiu = a[0]
        with mock.patch("playwright.sync_api.sync_playwright", Gerente):
            with self.assertRaises(ValueError):
                with comum.abrir_playwright() as p:
                    self.assertEqual(p, "p")
                    raise ValueError("defeito de verdade")
        self.assertIs(Gerente.saiu, ValueError)

    def test_reel_e_carrossel_abrem_pelo_abrir_playwright(self):
        """Driver que não sobe dá ErroAmbiente também no gerar() do Reel e do carrossel (e não só no abrir_playwright)."""
        from gerador import carrossel

        class DriverQueNaoSobe:
            def __enter__(self):
                raise Exception("Connection closed while reading from the driver")

            def __exit__(self, *a):
                return False
        d = pasta()
        with mock.patch("playwright.sync_api.sync_playwright", DriverQueNaoSobe):
            reel = {"tipo": "reel-mesa", "gancho": "Teste", "saida": str(d / "r"),
                    "pecas": [{"nome": "Escala", "icone": "calendario"}], "tela": {"arquivo": PNG, "frases": ["a *b*"]}}
            with self.assertRaises(ErroAmbiente) as c:
                reel_mesa.gerar(RAIZ / "reels" / "2026-12" / "teste.yaml", reel, so_previa=True)
            self.assertIn("driver do Playwright não subiu", str(c.exception))
            car = {"tipo": "carrossel", "marca": "u", "saida": str(d / "c"), "slides": [{"selo": "a"}]}
            with self.assertRaises(ErroAmbiente) as c:
                carrossel.gerar(RAIZ / "x.yaml", car, so_previa=True)
            self.assertIn("driver do Playwright não subiu", str(c.exception))

    def test_sem_o_pacote_playwright(self):
        with mock.patch.dict(sys.modules, {"playwright.sync_api": None}):
            with self.assertRaises(ErroAmbiente) as c:
                with comum.abrir_playwright():
                    self.fail("entrou no with sem o pacote")
        self.assertIn("falta o pacote playwright", str(c.exception))

    def test_sem_o_pacote_pyyaml_da_3(self):
        """Sem o PyYAML, o gerador sai com ERRO NO AMBIENTE (3), e não com o 1 do REVISAR."""
        ficha = pasta() / "f.yaml"
        ficha.write_text("tipo: reel-mesa\n", encoding="utf-8")
        out = io.StringIO()
        with mock.patch.dict(sys.modules, {"yaml": None}), contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(io.StringIO()):
            cod = cli.main([str(ficha), "--previa"])
        self.assertEqual(cod, 3)
        self.assertIn("ERRO NO AMBIENTE: falta o pacote PyYAML", out.getvalue())

    def test_sem_o_pacote_pyyaml_pela_linha_de_comando(self):
        """O mesmo num processo novo (pega também um `import yaml` de volta no topo do __main__)."""
        falso = pasta()
        (falso / "yaml.py").write_text("raise ImportError('PyYAML falso do teste')\n", encoding="utf-8")
        ficha = falso / "f.yaml"
        ficha.write_text("tipo: reel-mesa\n", encoding="utf-8")
        env = dict(os.environ, PYTHONPATH=str(falso), PYTHONDONTWRITEBYTECODE="1")
        r = subprocess.run([sys.executable, "-B", "-m", "gerador", str(ficha), "--previa"], cwd=RAIZ, env=env,
                           capture_output=True, timeout=60)
        self.assertEqual(r.returncode, 3, r.stderr.decode("utf-8", "replace")[-500:])
        self.assertIn("ERRO NO AMBIENTE: falta o pacote PyYAML", r.stdout.decode("utf-8", "replace"))

    def test_css_fontes(self):
        class Pagina:
            def __init__(self, faltam):
                self.faltam = faltam

            def evaluate(self, js, arg):
                assert js is comum.JS_FONTES and arg == list(comum.FONTES), (js[:20], arg)
                return self.faltam
        url = lambda f: "U/" + f.name  # noqa: E731
        for faltam, esperado in (([], []), (["Gelasio"], ["Gelasio-wght.ttf", "Gelasio-Italic-wght.ttf"]),
                                 (["Inter", "Gelasio"], ["Inter-slnt-wght.ttf", "Gelasio-wght.ttf", "Gelasio-Italic-wght.ttf"])):
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                css = comum.css_fontes(Pagina(faltam), url)
            self.assertEqual(css.count("@font-face"), len(esperado), faltam)
            for arq in esperado:
                self.assertIn(f"src:url('U/{arq}')", css)
            self.assertEqual(err.getvalue().count("não instalada no sistema"), len(faltam))
        for familia in comum.FONTES.values():
            for arq, _, _ in familia:
                self.assertTrue((comum.ASSETS / "fonts" / arq).is_file(), arq)

    def test_modelo_sem_fontes_igual_ao_modelo_sem_o_campo(self):
        """Onde a fonte está no sistema, `fontes` vem vazio e o HTML sai igual ao do modelo sem o {{ fontes }}."""
        import jinja2
        pasta_modelos = RAIZ / "gerador" / "modelos"
        texto = (pasta_modelos / "reel_mesa.html.j2").read_text(encoding="utf-8")
        self.assertEqual(texto.count("{{ fontes }}"), 1)
        sem_campo = texto.replace("<style>{{ fontes }}", "<style>")
        env = jinja2.Environment(loader=jinja2.FileSystemLoader(str(pasta_modelos)), autoescape=False)
        f = yaml.safe_load((RAIZ / "reels" / "2026-12" / "reel-02-mesa-de-controle.yaml").read_text(encoding="utf-8"))
        dados, *_ = montar(f)
        antes = jinja2.Environment(autoescape=False).from_string(sem_campo).render(**dados)
        self.assertEqual(env.get_template("reel_mesa.html.j2").render(**dados, fontes=""), antes)
        self.assertEqual(env.get_template("reel_mesa.html.j2").render(**dados), antes)
        self.assertIn("<style>@font-face{x}", env.get_template("reel_mesa.html.j2").render(**dados, fontes="@font-face{x}"))


# ------------------------------------------------------------------ linha de comando
class LinhaDeComando(unittest.TestCase):
    def test_args(self):
        self.assertEqual(cli._args(["f.yaml"]), ("f.yaml", {}))
        self.assertEqual(cli._args(["--previa", "f.yaml"]), ("f.yaml", {"previa": True}))
        self.assertEqual(cli._args(["f.yaml", "--quadros", "1.2,4.5", "--saida", "x/y"]),
                         ("f.yaml", {"quadros": "1.2,4.5", "saida": "x/y"}))
        for argv, trecho in ((["f.yaml", "--quadros"], "--quadros precisa de um valor"),
                             (["f.yaml", "--saida", "--previa"], "--saida precisa de um valor"),
                             (["f.yaml", "--previaa"], "opção desconhecida: --previaa"),
                             (["a.yaml", "b.yaml"], "uma ficha por vez"), (["--previa"], "falta o caminho da ficha")):
            with self.assertRaises(ErroFicha) as e:
                cli._args(argv)
            self.assertIn(trecho, str(e.exception))

    def main(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            cod = cli.main(argv)
        return cod, out.getvalue(), err.getvalue()

    def ficha(self, texto, enc="utf-8"):
        p = pasta() / "f.yaml"
        p.write_bytes(texto.encode(enc))
        return str(p)

    def test_erros_de_ficha_dao_2(self):
        casos = [([self.ficha("# nada\n")], "a ficha está vazia"), ([self.ficha("tipo: reel\ngancho: \"x\n")], "YAML inválido"),
                 ([self.ficha("- a\n- b\n")], "a ficha está vazia ou não é uma lista de campos"),
                 ([str(pasta() / "nao-existe.yaml")], "não consegui abrir a ficha"), ([self.ficha("tipo: post\n")], "tipo: reel-conversa, reel-pasta, reel-bloqueio, reel-mesa ou carrossel"),
                 ([self.ficha("tipo: reel-mesa\n"), "--quadros", "a,b"], "--quadros: segundos separados por vírgula"),
                 ([self.ficha("tipo: reel-mesa\ngancho: \"Quem trabalha no *sábado*?\"\n", enc="cp1252")], "precisa estar em UTF-8")]
        for argv, trecho in casos:
            cod, out, _ = self.main(argv)
            self.assertEqual(cod, 2, argv)
            self.assertIn("ERRO NA FICHA: ", out)
            self.assertIn(trecho, out, argv)

    def test_ajuda(self):
        cod, out, _ = self.main(["--help"])
        self.assertEqual(cod, 0)
        self.assertIn("--saida", out)

    def test_ambiente_e_falha_dao_3_e_saida_troca_a_ficha(self):
        f = self.ficha("tipo: reel-mesa\nsaida: reels/2026-12/nao-usar\n")
        with mock.patch.object(reel_mesa, "gerar", side_effect=ErroAmbiente("sem ffmpeg")):
            cod, out, _ = self.main([f])
        self.assertEqual((cod, out.strip()), (3, "ERRO NO AMBIENTE: sem ffmpeg"))
        with mock.patch.object(reel_mesa, "gerar", side_effect=RuntimeError("boom")):
            cod, out, err = self.main([f])
        self.assertEqual(cod, 3)
        self.assertIn("ERRO: a peça não foi gerada", out)
        self.assertIn("RuntimeError: boom", err)
        visto = {}

        def gerar(ficha_path, ficha, so_previa, quadros):
            visto.update(ficha=ficha, so_previa=so_previa, quadros=quadros)
            return {"html": "h", "previa": "p", "duracao": 1.0, "problemas": [], "avisos": []}
        with mock.patch.object(reel_mesa, "gerar", side_effect=gerar):
            cod, out, _ = self.main([f, "--saida", "C:/teste/x", "--previa", "--quadros", "1,2.5"])
        self.assertEqual(cod, 0)
        self.assertEqual((visto["ficha"]["saida"], visto["so_previa"], visto["quadros"]), ("C:/teste/x", True, [1.0, 2.5]))
        self.assertTrue(out.strip().endswith("OK"))


class TestReelsDeCena(unittest.TestCase):
    """Conversa e pasta: as fichas reais montam em ordem de tempo e os erros da ficha aparecem."""

    def ficha(self, nome):
        return yaml.safe_load((RAIZ / "reels" / "2027-01" / nome).read_text(encoding="utf-8"))

    def test_fichas_de_janeiro(self):
        for mod, nome in ((reel_conversa, "reel-07-grupo-da-equipe.yaml"), (reel_conversa, "reserva-freela-no-sabado.yaml"),
                          (reel_pasta, "reel-08-escala-final.yaml"), (reel_bloqueio, "reel-09-seis-da-manha.yaml")):
            with self.subTest(nome):
                dados, sons, teclas, textos = mod.montar(self.ficha(nome), RAIZ / "reels" / "2027-01")
                tempos = [i["t"] for i in dados["itens"]]
                self.assertEqual(tempos, sorted(tempos))
                self.assertLess(dados["fim"], dados["total"])
                self.assertLess(dados["total"], 22)
                self.assertTrue(all(t < dados["total"] for t, _ in sons))
                self.assertEqual(comum.conferir_texto(textos), [])

    def test_erros_da_ficha(self):
        f = self.ficha("reel-07-grupo-da-equipe.yaml")
        f["mensagens"].append({"quem": "Bia"})
        with self.assertRaises(ErroFicha):
            reel_conversa.montar(f, RAIZ)
        f = self.ficha("reel-08-escala-final.yaml")
        del f["aviso"]
        with self.assertRaises(ErroFicha):
            reel_pasta.montar(f, RAIZ)


if __name__ == "__main__":
    unittest.main()
