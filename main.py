from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Sequence

from config import SUPPORTED_EXTENSIONS, get_aws_region
from document_parser import extract_lines, generate_text_content, save_results
from textract_service import (
    AwsConnectionError,
    AwsCredentialsError,
    AwsRegionError,
    TextractError,
    TextractPermissionError,
    analyze_document,
    create_textract_client,
    detect_document_text,
)


class InputValidationError(Exception):
    __slots__ = ()


@dataclass(frozen=True)
class CommandArguments:
    document_path: Path
    mode: Literal["text", "analyze"]
    region: str | None
    profile: str | None


def parse_arguments(arguments: Sequence[str] | None = None) -> CommandArguments:
    parser = argparse.ArgumentParser(
        description="Extrai texto, formulários e tabelas de imagens com o Amazon Textract."
    )
    parser.add_argument("document_path", type=Path, help="Caminho da imagem PNG, JPG ou JPEG.")
    parser.add_argument(
        "--mode",
        choices=("text", "analyze"),
        required=True,
        help="text para texto e linhas; analyze para formulários e tabelas.",
    )
    parser.add_argument("--region", help="Região AWS, como us-east-1.")
    parser.add_argument("--profile", help="Nome do perfil AWS CLI a ser utilizado.")
    parsed = parser.parse_args(arguments)
    return CommandArguments(
        document_path=parsed.document_path,
        mode=parsed.mode,
        region=parsed.region,
        profile=parsed.profile,
    )


def validate_document_path(document_path: Path) -> Path:
    normalized_path = document_path.expanduser().resolve()
    if not normalized_path.is_file():
        raise InputValidationError(f"O arquivo '{document_path}' não existe ou não é um arquivo válido.")
    if normalized_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise InputValidationError(
            f"Extensão inválida para '{document_path}'. Use um dos formatos: {supported}."
        )
    return normalized_path


def display_result(
    document_path: Path,
    mode: Literal["text", "analyze"],
    line_count: int,
    text_content: str,
    json_path: Path,
    text_path: Path,
) -> None:
    mode_name = "detect_document_text" if mode == "text" else "analyze_document"
    print(f"Arquivo processado: {document_path}")
    print(f"Tipo de análise executada: {mode_name}")
    print(f"Quantidade de linhas encontradas: {line_count}")
    print("Texto extraído:")
    print(text_content.rstrip())
    print(f"Resposta JSON salva em: {json_path}")
    print(f"Texto extraído salvo em: {text_path}")


def main(arguments: Sequence[str] | None = None) -> int:
    try:
        command = parse_arguments(arguments)
        document_path = validate_document_path(command.document_path)
        region = get_aws_region(command.region)
        client = create_textract_client(region=region, profile=command.profile)
        response = (
            detect_document_text(client, document_path)
            if command.mode == "text"
            else analyze_document(client, document_path)
        )
        text_content = generate_text_content(response, command.mode)
        output_files = save_results(response, text_content, document_path)
        display_result(
            document_path=document_path,
            mode=command.mode,
            line_count=len(extract_lines(response)),
            text_content=text_content,
            json_path=output_files.json_path,
            text_path=output_files.text_path,
        )
        return 0
    except InputValidationError as error:
        print(f"Erro de validação: {error}", file=sys.stderr)
    except AwsCredentialsError as error:
        print(f"Erro de credenciais AWS: {error}", file=sys.stderr)
    except TextractPermissionError as error:
        print(f"Erro de permissão: {error}", file=sys.stderr)
    except AwsRegionError as error:
        print(f"Erro de região AWS: {error}", file=sys.stderr)
    except AwsConnectionError as error:
        print(f"Erro de comunicação: {error}", file=sys.stderr)
    except TextractError as error:
        print(f"Erro no Amazon Textract: {error}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
