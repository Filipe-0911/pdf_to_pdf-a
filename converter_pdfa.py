#!/usr/bin/env python3
"""
Converte arquivos .pdf da pasta `arquivos_pdf` para o formato PDF/A
e salva os documentos convertidos na pasta `arquivos_pdfa`.

Requer o Ghostscript instalado no sistema (`gs` no Linux/macOS ou `gswin64c`/`gswin32c` no Windows).
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
PASTA_ENTRADA_PADRAO = BASE_DIR / "arquivos_pdf"
PASTA_SAIDA_PADRAO = BASE_DIR / "arquivos_pdfa"


def localizar_ghostscript() -> str | None:
    """Retorna o executável do Ghostscript disponível no PATH."""
    for nome in ("gs", "gswin64c", "gswin32c"):
        caminho = shutil.which(nome)
        if caminho:
            return caminho
    return None


def localizar_perfil_icc() -> Path | None:
    """Localiza o perfil ICC sRGB do Ghostscript no sistema."""
    candidatos = [
        Path("/usr/share/color/icc/ghostscript/srgb.icc"),
        Path("/usr/share/color/icc/ghostscript/default_rgb.icc"),
    ]
    for raiz in (Path("/usr/share/ghostscript"), Path("/usr/local/share/ghostscript")):
        if raiz.exists():
            candidatos.extend(sorted(raiz.glob("*/iccprofiles/srgb.icc"), reverse=True))
            candidatos.extend(sorted(raiz.glob("*/iccprofiles/default_rgb.icc"), reverse=True))

    for caminho in candidatos:
        if caminho.is_file():
            return caminho.resolve()
    return None


def gerar_pdfa_def(caminho_icc: Path) -> str:
    """Gera o conteúdo PostScript para embutir o perfil ICC e OutputIntent PDF/A."""
    icc_escapado = str(caminho_icc).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    return (
        "%!\n"
        f"/ICCProfile ({icc_escapado}) def\n"
        "[/_objdef {icc_PDFA} /type /stream /OBJ pdfmark\n"
        "[{icc_PDFA} << /N 3 >> /PUT pdfmark\n"
        "[{icc_PDFA} ICCProfile (r) file /PUT pdfmark\n"
        "[/_objdef {OutputIntent_PDFA} /type /dict /OBJ pdfmark\n"
        "[{OutputIntent_PDFA} <<\n"
        "  /Type /OutputIntent\n"
        "  /S /GTS_PDFA1\n"
        "  /DestOutputProfile {icc_PDFA}\n"
        "  /OutputConditionIdentifier (sRGB)\n"
        ">> /PUT pdfmark\n"
        "[{Catalog} <</OutputIntents [ {OutputIntent_PDFA} ]>> /PUT pdfmark\n"
    )


def converter_para_pdfa(
    gs_exec: str,
    arquivo_entrada: Path,
    arquivo_saida: Path,
    nivel_pdfa: int = 2,
    caminho_icc: Path | None = None,
) -> tuple[bool, str]:
    """
    Converte um arquivo PDF para PDF/A usando Ghostscript.

    Args:
        gs_exec: Caminho do executável do Ghostscript.
        arquivo_entrada: Caminho do PDF original.
        arquivo_saida: Caminho de destino do PDF/A.
        nivel_pdfa: Versão do padrão PDF/A (1 = PDF/A-1b, 2 = PDF/A-2b, 3 = PDF/A-3b).
        caminho_icc: Caminho opcional do perfil ICC sRGB para embutir OutputIntent.

    Returns:
        Tupla (sucesso, mensagem_erro).
    """
    arquivo_saida.parent.mkdir(parents=True, exist_ok=True)

    # Grava em arquivo temporário na mesma pasta de destino para evitar
    # arquivos corrompidos caso a conversão falhe no meio do processo.
    with tempfile.NamedTemporaryFile(
        dir=arquivo_saida.parent,
        prefix=".tmp_",
        suffix=".pdf",
        delete=False,
    ) as tmp:
        caminho_temp = Path(tmp.name)

    caminho_pdfa_def: Path | None = None
    try:
        comando = [
            gs_exec,
            f"-dPDFA={nivel_pdfa}",
            "-dBATCH",
            "-dNOPAUSE",
            "-dQUIET",
            "-sColorConversionStrategy=RGB",
            "-sProcessColorModel=DeviceRGB",
            "-sDEVICE=pdfwrite",
            "-dPDFACompatibilityPolicy=1",
        ]

        if caminho_icc is not None:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                prefix="pdfa_def_",
                suffix=".ps",
                delete=False,
            ) as ps_tmp:
                ps_tmp.write(gerar_pdfa_def(caminho_icc))
                caminho_pdfa_def = Path(ps_tmp.name)

            comando.append(f"--permit-file-read={caminho_icc}")
            comando.append(f"-sOutputFile={caminho_temp}")
            comando.append(str(caminho_pdfa_def))
            comando.append(str(arquivo_entrada))
        else:
            comando.append(f"-sOutputFile={caminho_temp}")
            comando.append(str(arquivo_entrada))

        resultado = subprocess.run(
            comando,
            capture_output=True,
            text=True,
            check=False,
        )

        if resultado.returncode != 0 or not caminho_temp.exists() or caminho_temp.stat().st_size == 0:
            caminho_temp.unlink(missing_ok=True)
            erro = (resultado.stderr or resultado.stdout or "Erro desconhecido no Ghostscript.").strip()
            return False, erro

        caminho_temp.replace(arquivo_saida)
        return True, ""
    except Exception as exc:
        caminho_temp.unlink(missing_ok=True)
        return False, str(exc)
    finally:
        if caminho_pdfa_def is not None:
            caminho_pdfa_def.unlink(missing_ok=True)


def listar_pdfs(pasta_entrada: Path, recursivo: bool = False) -> list[Path]:
    """Lista todos os arquivos .pdf (case-insensitive) na pasta de entrada."""
    iterador = pasta_entrada.rglob("*") if recursivo else pasta_entrada.iterdir()
    return sorted(
        caminho
        for caminho in iterador
        if caminho.is_file() and caminho.suffix.lower() == ".pdf"
    )


def criar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Converte arquivos .pdf de `arquivos_pdf` para PDF/A em `arquivos_pdfa`."
    )
    parser.add_argument(
        "--entrada",
        type=Path,
        default=PASTA_ENTRADA_PADRAO,
        help=f"Pasta com os arquivos PDF originais (padrão: {PASTA_ENTRADA_PADRAO})",
    )
    parser.add_argument(
        "--saida",
        type=Path,
        default=PASTA_SAIDA_PADRAO,
        help=f"Pasta onde os PDF/A serão salvos (padrão: {PASTA_SAIDA_PADRAO})",
    )
    parser.add_argument(
        "--pdfa",
        type=int,
        choices=(1, 2, 3),
        default=2,
        help="Versão do padrão PDF/A: 1 (PDF/A-1b), 2 (PDF/A-2b, padrão), 3 (PDF/A-3b).",
    )
    parser.add_argument(
        "--recursivo",
        action="store_true",
        help="Procura arquivos .pdf também em subpastas, preservando a estrutura na saída.",
    )
    parser.add_argument(
        "--ignorar-existentes",
        action="store_true",
        help="Não reconverte arquivos que já existem na pasta de saída.",
    )
    return parser


def main() -> int:
    args = criar_parser().parse_args()

    pasta_entrada: Path = args.entrada.resolve()
    pasta_saida: Path = args.saida.resolve()

    pasta_entrada.mkdir(parents=True, exist_ok=True)
    pasta_saida.mkdir(parents=True, exist_ok=True)

    gs_exec = localizar_ghostscript()
    if not gs_exec:
        print(
            "Erro: Ghostscript não encontrado no sistema.\n"
            "No Ubuntu/Debian, instale com: sudo apt install ghostscript",
            file=sys.stderr,
        )
        return 1

    caminho_icc = localizar_perfil_icc()

    pdfs = listar_pdfs(pasta_entrada, recursivo=args.recursivo)
    if not pdfs:
        print(f"Nenhum arquivo .pdf encontrado em: {pasta_entrada}")
        print("Coloque os arquivos PDF nessa pasta e execute o script novamente.")
        return 0

    print(f"Pasta de entrada: {pasta_entrada}")
    print(f"Pasta de saída:   {pasta_saida}")
    print(f"Padrão:           PDF/A-{args.pdfa}b")
    print(f"Arquivos encontrados: {len(pdfs)}\n")

    convertidos = 0
    ignorados = 0
    falhas = 0

    for indice, pdf_entrada in enumerate(pdfs, start=1):
        caminho_relativo = pdf_entrada.relative_to(pasta_entrada)
        pdf_saida = pasta_saida / caminho_relativo

        if args.ignorar_existentes and pdf_saida.exists():
            print(f"[{indice}/{len(pdfs)}] Ignorado (já existe): {caminho_relativo}")
            ignorados += 1
            continue

        print(f"[{indice}/{len(pdfs)}] Convertendo: {caminho_relativo} ... ", end="", flush=True)
        sucesso, erro = converter_para_pdfa(
            gs_exec=gs_exec,
            arquivo_entrada=pdf_entrada,
            arquivo_saida=pdf_saida,
            nivel_pdfa=args.pdfa,
            caminho_icc=caminho_icc,
        )

        if sucesso:
            print("OK")
            convertidos += 1
        else:
            print("FALHOU")
            print(f"    Motivo: {erro}", file=sys.stderr)
            falhas += 1

    print("\nResumo:")
    print(f"  Convertidos: {convertidos}")
    if ignorados:
        print(f"  Ignorados:   {ignorados}")
    print(f"  Falhas:      {falhas}")

    return 0 if falhas == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
