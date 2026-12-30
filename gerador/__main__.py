"""Uso (no Linux e no macOS, python3; no Windows, python ou py):
  python -m gerador <ficha.yaml>            gera a peça inteira (PNGs ou MP4) e a prévia
  python -m gerador <ficha.yaml> --previa   só a prévia e as checagens (rápido, para conferir)
  python -m gerador <ficha.yaml> --quadros 1.2,4.5   prévia com esses instantes (Reels)
  python -m gerador <ficha.yaml> --saida <caminho>   grava em outro lugar (troca o `saida` da ficha)

Sai com 0 (OK), 1 (REVISAR: problema de layout, arquivo faltando ou texto que fere as regras do
PROJETO.md; aceite uma regra de propósito com `regras_aceitas` na ficha), 2 (ERRO NA FICHA) ou
3 (ERRO: falta algo na máquina ou falha inesperada; a peça não foi gerada).
"""
import sys
import traceback

from .comum import ErroAmbiente, ErroFicha

COM_VALOR = ("--quadros", "--saida")


def _args(argv):
    """Separa a ficha das opções. Chamada errada sai como ERRO NA FICHA (código 2)."""
    ficha_path, op, i = None, {}, 0
    while i < len(argv):
        a = argv[i]
        if a == "--previa":
            op["previa"] = True
        elif a in COM_VALOR:
            if i + 1 >= len(argv) or argv[i + 1].startswith("--"):
                raise ErroFicha(f"{a} precisa de um valor")
            op[a[2:]] = argv[i + 1]
            i += 1
        elif a.startswith("--"):
            raise ErroFicha(f"opção desconhecida: {a} (use --previa, --quadros ou --saida)")
        elif ficha_path is None:
            ficha_path = a
        else:
            raise ErroFicha(f"uma ficha por vez (sobrou {a})")
        i += 1
    if ficha_path is None:
        raise ErroFicha("falta o caminho da ficha")
    return ficha_path, op


def _ler(ficha_path):
    try:
        import yaml  # aqui, e não no topo: sem o pacote, sai ERRO NO AMBIENTE (3) e não o 1 do REVISAR
    except ImportError as e:
        raise ErroAmbiente("falta o pacote PyYAML: pip install -r gerador/requirements.txt") from e
    try:
        with open(ficha_path, encoding="utf-8") as f:
            ficha = yaml.safe_load(f)
    except OSError as e:
        raise ErroFicha(f"não consegui abrir a ficha {ficha_path}: {e.strerror}") from None
    except UnicodeDecodeError:
        raise ErroFicha(f"a ficha precisa estar em UTF-8 ({ficha_path} não está; salve de novo como UTF-8)") from None
    except yaml.YAMLError as e:
        raise ErroFicha(f"YAML inválido em {ficha_path}: {e}") from None
    if not isinstance(ficha, dict):
        raise ErroFicha("a ficha está vazia ou não é uma lista de campos (tipo, gancho, slides...)")
    return ficha


def main(argv):
    # saída em UTF-8 também no Windows com a saída redirecionada (lá o padrão é cp1252 e um emoji derruba o print)
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    try:
        ficha_path, op = _args(argv)
        quadros = None
        if "quadros" in op:
            try:
                quadros = [float(x) for x in op["quadros"].split(",")]
            except ValueError:
                raise ErroFicha(f"--quadros: segundos separados por vírgula, ex.: 1.2,4.5 (veio '{op['quadros']}')") from None
        ficha = _ler(ficha_path)
        if "saida" in op:
            ficha["saida"] = op["saida"]
        tipo = ficha.get("tipo")
        if tipo == "reel-mesa":
            from . import reel_mesa as mod
        elif tipo == "reel-conversa":
            from . import reel_conversa as mod
        elif tipo == "reel-pasta":
            from . import reel_pasta as mod
        elif tipo == "reel-bloqueio":
            from . import reel_bloqueio as mod
        elif tipo == "carrossel":
            from . import carrossel as mod
        else:
            raise ErroFicha("tipo: reel-conversa, reel-pasta, reel-bloqueio, reel-mesa ou carrossel")
        r = mod.gerar(ficha_path, ficha, so_previa=op.get("previa", False), quadros=quadros)
    except ErroFicha as e:
        print(f"ERRO NA FICHA: {e}")
        return 2
    except ErroAmbiente as e:
        print(f"ERRO NO AMBIENTE: {e}")
        return 3
    except Exception:
        traceback.print_exc()
        print("ERRO: a peça não foi gerada (falha inesperada; detalhe acima)")
        return 3

    for k in ("mp4", "pasta", "html", "previa"):
        if r.get(k):
            print(f"{k}: {r[k]}")
    if r.get("duracao"):
        print(f"duração: {r['duracao']:.1f}s")
    for onde, trecho, motivo, padrao in r["avisos"]:
        print(f"REGRA ({onde}): '{trecho}' -> {motivo}  [para aceitar: regras_aceitas: [{padrao}]]")
    for p in r["problemas"]:
        print(f"PROBLEMA: {p}")
    ok = not r["avisos"] and not r["problemas"]
    print("OK" if ok else "REVISAR")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
