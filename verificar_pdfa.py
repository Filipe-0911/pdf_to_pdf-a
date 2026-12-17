#!/usr/bin/env python3
"""
Verifica recursivamente todos os arquivos na pasta `arquivos_pdfa`
para confirmar se estão no padrão PDF/A.

Usa apenas a biblioteca padrão do Python (sem dependências externas).
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
PASTA_PADRAO = BASE_DIR / "arquivos_pdfa"

# Expressões para extrair pdfaid:part e pdfaid:conformance em atributos ou elementos XML (XMP)
RE_PART_ATTR = re.compile(rb"pdfaid:part\s*=\s*['\"](\d+)['\"]", re.IGNORECASE)
RE_PART_TAG = re.compile(rb"<pdfaid:part>\s*(\d+)\s*</pdfaid:part>", re.IGNORECASE)
RE_CONF_ATTR = re.compile(rb"pdfaid:conformance\s*=\s*['\"]([A-Za-z]+)['\"]", re.IGNORECASE)
RE_CONF_TAG = re.compile(rb"<pdfaid:conformance>\s*([A-Za-z]+)\s*</pdfaid:conformance>", re.IGNORECASE)
RE_OUTPUT_INTENT = re.compile(rb"/GTS_PDFA1\b")


@dataclass
class ResultadoVerificacao:
    arquivo: Path
    valido: bool
    versao_pdfa: str | None = None
    tem_output_intent: bool = False
    motivo: str = ""


def verificar_arquivo_pdfa(caminho: Path, exigir_output_intent: bool = False) -> ResultadoVerificacao:
    """Verifica se um arquivo individual é um PDF com metadados PDF/A."""
    if caminho.suffix.lower() != ".pdf":
        return ResultadoVerificacao(
            arquivo=caminho,
            valido=False,
            motivo="Extensão diferente de .pdf",
        )

    try:
        dados = caminho.read_bytes()
    except OSError as exc:
        return ResultadoVerificacao(
            arquivo=caminho,
            valido=False,
            motivo=f"Erro ao ler arquivo: {exc}",
        )

    if not dados.startswith(b"%PDF-"):
        return ResultadoVerificacao(
            arquivo=caminho,
            valido=False,
            motivo="Arquivo não possui cabeçalho PDF válido (%PDF-)",
        )

    match_part = RE_PART_ATTR.search(dados) or RE_PART_TAG.search(dados)
    match_conf = RE_CONF_ATTR.search(dados) or RE_CONF_TAG.search(dados)
    tem_output_intent = bool(RE_OUTPUT_INTENT.search(dados))

    if not match_part:
        return ResultadoVerificacao(
            arquivo=caminho,
            valido=False,
            tem_output_intent=tem_output_intent,
            motivo="Metadados PDF/A (pdfaid:part) não encontrados",
        )

    parte = match_part.group(1).decode("ascii", errors="ignore")
    conformidade = (
        match_conf.group(1).decode("ascii", errors="ignore").lower()
        if match_conf
        else ""
    )
    versao = f"PDF/A-{parte}{conformidade}"

    if parte != "4" and not conformidade:
        return ResultadoVerificacao(
            arquivo=caminho,
            valido=False,
            versao_pdfa=versao,
            tem_output_intent=tem_output_intent,
            motivo="Nível de conformidade PDF/A (pdfaid:conformance) não encontrado",
        )

    if exigir_output_intent and not tem_output_intent:
        return ResultadoVerificacao(
            arquivo=caminho,
            valido=False,
            versao_pdfa=versao,
            tem_output_intent=False,
            motivo="Perfil de saída OutputIntent (/GTS_PDFA1) não encontrado",
        )

    return ResultadoVerificacao(
        arquivo=caminho,
        valido=True,
        versao_pdfa=versao,
        tem_output_intent=tem_output_intent,
    )


def listar_arquivos_recursivo(pasta: Path) -> list[Path]:
    """Lista recursivamente todos os arquivos regulares da pasta."""
    return sorted(
        caminho
        for caminho in pasta.rglob("*")
        if caminho.is_file() and caminho.name != ".gitkeep"
    )


def criar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Verifica recursivamente se todos os arquivos em `arquivos_pdfa` estão em PDF/A."
    )
    parser.add_argument(
        "--pasta",
        type=Path,
        default=PASTA_PADRAO,
        help=f"Pasta a ser verificada recursivamente (padrão: {PASTA_PADRAO})",
    )
    parser.add_argument(
        "--somente-erros",
        action="store_true",
        help="Mostra apenas os arquivos que não estão em PDF/A.",
    )
    parser.add_argument(
        "--exigir-output-intent",
        action="store_true",
        help="Exige também a presença de OutputIntent (/GTS_PDFA1) para considerar válido.",
    )
    return parser


def main() -> int:
    args = criar_parser().parse_args()
    pasta: Path = args.pasta.resolve()

    if not pasta.exists():
        print(f"Erro: pasta não encontrada: {pasta}", file=sys.stderr)
        return 1

    arquivos = listar_arquivos_recursivo(pasta)
    if not arquivos:
        print(f"Nenhum arquivo encontrado em: {pasta}")
        return 0

    print(f"Verificando recursivamente: {pasta}")
    print(f"Arquivos encontrados: {len(arquivos)}\n")

    validos = 0
    invalidos = 0

    for indice, arquivo in enumerate(arquivos, start=1):
        relativo = arquivo.relative_to(pasta)
        resultado = verificar_arquivo_pdfa(
            arquivo,
            exigir_output_intent=args.exigir_output_intent,
        )

        if resultado.valido:
            validos += 1
            if not args.somente_erros:
                aviso = "" if resultado.tem_output_intent else " [aviso: sem OutputIntent]"
                print(f"[{indice}/{len(arquivos)}] OK      ({resultado.versao_pdfa}){aviso} - {relativo}")
        else:
            invalidos += 1
            print(f"[{indice}/{len(arquivos)}] INVÁLIDO - {relativo}")
            print(f"    Motivo: {resultado.motivo}")

    print("\nResumo:")
    print(f"  Total verificados: {len(arquivos)}")
    print(f"  Válidos (PDF/A):   {validos}")
    print(f"  Inválidos:         {invalidos}")

    if invalidos == 0:
        print("\nTodos os arquivos estão em PDF/A!")
        return 0

    print("\nAtenção: existem arquivos que NÃO estão em PDF/A.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
