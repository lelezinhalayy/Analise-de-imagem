from __future__ import annotations

from pathlib import Path
from typing import Any

import boto3
from botocore.client import BaseClient
from botocore.exceptions import (
    BotoCoreError,
    ClientError,
    ConnectTimeoutError,
    EndpointConnectionError,
    InvalidRegionError,
    NoCredentialsError,
    NoRegionError,
    PartialCredentialsError,
    ProfileNotFound,
    ReadTimeoutError,
)


class TextractError(Exception):
    __slots__ = ()


class AwsCredentialsError(TextractError):
    __slots__ = ()


class TextractPermissionError(TextractError):
    __slots__ = ()


class AwsRegionError(TextractError):
    __slots__ = ()


class AwsConnectionError(TextractError):
    __slots__ = ()


class TextractServiceError(TextractError):
    __slots__ = ()


def create_textract_client(region: str, profile: str | None = None) -> BaseClient:
    try:
        session = boto3.Session(profile_name=profile, region_name=region)
        credentials = session.get_credentials()
        if credentials is None:
            raise AwsCredentialsError(
                "Nenhuma credencial AWS foi encontrada. Configure o AWS CLI, variáveis de ambiente ou um perfil AWS."
            )
        credentials.get_frozen_credentials()
        return session.client("textract")
    except AwsCredentialsError:
        raise
    except (NoCredentialsError, PartialCredentialsError, ProfileNotFound) as error:
        raise AwsCredentialsError(
            "Não foi possível carregar as credenciais AWS. Verifique o AWS CLI, as variáveis de ambiente ou o perfil informado."
        ) from error
    except (NoRegionError, InvalidRegionError, ValueError) as error:
        raise AwsRegionError(
            f"A região AWS '{region}' é inválida ou não pôde ser configurada."
        ) from error
    except (EndpointConnectionError, ConnectTimeoutError, ReadTimeoutError) as error:
        raise AwsConnectionError(
            "Não foi possível conectar à AWS ao criar o cliente Textract."
        ) from error
    except BotoCoreError as error:
        raise TextractServiceError(
            "Ocorreu um erro ao configurar o cliente Amazon Textract."
        ) from error


def detect_document_text(client: BaseClient, document_path: Path) -> dict[str, Any]:
    return _process_document(client, document_path, "text")


def analyze_document(client: BaseClient, document_path: Path) -> dict[str, Any]:
    return _process_document(client, document_path, "analyze")


def _process_document(
    client: BaseClient, document_path: Path, mode: str
) -> dict[str, Any]:
    try:
        document_bytes = document_path.read_bytes()
        if mode == "text":
            return client.detect_document_text(Document={"Bytes": document_bytes})
        return client.analyze_document(
            Document={"Bytes": document_bytes}, FeatureTypes=["FORMS", "TABLES"]
        )
    except OSError as error:
        raise TextractServiceError(
            f"Não foi possível ler o arquivo '{document_path}'."
        ) from error
    except (NoCredentialsError, PartialCredentialsError) as error:
        raise AwsCredentialsError(
            "As credenciais AWS não estão disponíveis para executar a análise."
        ) from error
    except ClientError as error:
        _raise_client_error(error)
    except (EndpointConnectionError, ConnectTimeoutError, ReadTimeoutError) as error:
        raise AwsConnectionError(
            "Falha na comunicação com a AWS. Verifique a conexão de rede e tente novamente."
        ) from error
    except (NoRegionError, InvalidRegionError) as error:
        raise AwsRegionError("A região AWS configurada é inválida.") from error
    except BotoCoreError as error:
        raise TextractServiceError(
            "Ocorreu uma falha ao comunicar com o Amazon Textract."
        ) from error


def _raise_client_error(error: ClientError) -> None:
    error_data = error.response.get("Error", {})
    error_code = str(error_data.get("Code", ""))
    error_message = str(error_data.get("Message", "Erro retornado pelo Amazon Textract."))
    permission_errors = {
        "AccessDenied",
        "AccessDeniedException",
        "UnauthorizedOperation",
        "UnrecognizedClientException",
    }
    region_errors = {"InvalidRegion", "InvalidRegionException"}
    if error_code in permission_errors:
        raise TextractPermissionError(
            "Acesso negado ao Amazon Textract. Verifique as permissões IAM da credencial utilizada."
        ) from error
    if error_code in region_errors:
        raise AwsRegionError("A região AWS configurada é inválida.") from error
    raise TextractServiceError(
        f"O Amazon Textract retornou o erro {error_code}: {error_message}"
    ) from error
