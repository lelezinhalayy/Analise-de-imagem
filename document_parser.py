from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from config import RESULTS_DIR


@dataclass(frozen=True)
class FormField:
    key: str
    value: str


@dataclass(frozen=True)
class OutputFiles:
    json_path: Path
    text_path: Path


def extract_lines(response: dict[str, Any]) -> list[str]:
    return [
        str(block.get("Text", "")).strip()
        for block in _get_blocks(response)
        if block.get("BlockType") == "LINE" and str(block.get("Text", "")).strip()
    ]


def extract_form_fields(response: dict[str, Any]) -> list[FormField]:
    blocks = _get_blocks(response)
    blocks_by_id = _map_blocks_by_id(blocks)
    fields: list[FormField] = []
    for block in blocks:
        if block.get("BlockType") != "KEY_VALUE_SET" or "KEY" not in block.get("EntityTypes", []):
            continue
        key = _extract_block_text(block, blocks_by_id)
        value_block_ids = _get_related_ids(block, "VALUE")
        values = [
            _extract_block_text(blocks_by_id[value_id], blocks_by_id)
            for value_id in value_block_ids
            if value_id in blocks_by_id
        ]
        value = " ".join(item for item in values if item).strip()
        if key:
            fields.append(FormField(key=key, value=value))
    return fields


def extract_tables(response: dict[str, Any]) -> list[list[list[str]]]:
    blocks = _get_blocks(response)
    blocks_by_id = _map_blocks_by_id(blocks)
    tables: list[list[list[str]]] = []
    for table_block in blocks:
        if table_block.get("BlockType") != "TABLE":
            continue
        cells = [
            blocks_by_id[cell_id]
            for cell_id in _get_related_ids(table_block, "CHILD")
            if cell_id in blocks_by_id and blocks_by_id[cell_id].get("BlockType") == "CELL"
        ]
        tables.append(_build_table(cells, blocks_by_id))
    return tables


def generate_text_content(response: dict[str, Any], mode: str) -> str:
    lines = extract_lines(response)
    sections: list[str] = ["TEXTO EXTRAÍDO", "\n".join(lines) or "Nenhuma linha foi encontrada."]
    if mode == "analyze":
        sections.extend(_format_form_section(extract_form_fields(response)))
        sections.extend(_format_table_section(extract_tables(response)))
    return "\n\n".join(sections).strip() + "\n"


def save_results(
    response: dict[str, Any], text_content: str, document_path: Path
) -> OutputFiles:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    base_name = f"{document_path.stem}_{timestamp}_textract"
    json_path = RESULTS_DIR / f"{base_name}.json"
    text_path = RESULTS_DIR / f"{base_name}.txt"
    json_path.write_text(
        json.dumps(response, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
    )
    text_path.write_text(text_content, encoding="utf-8")
    return OutputFiles(json_path=json_path, text_path=text_path)


def _get_blocks(response: dict[str, Any]) -> list[dict[str, Any]]:
    blocks = response.get("Blocks", [])
    return [block for block in blocks if isinstance(block, dict)]


def _map_blocks_by_id(blocks: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {
        str(block["Id"]): block
        for block in blocks
        if isinstance(block.get("Id"), str) and block["Id"]
    }


def _get_related_ids(block: dict[str, Any], relationship_type: str) -> list[str]:
    relationships = block.get("Relationships", [])
    related_ids: list[str] = []
    for relationship in relationships:
        if not isinstance(relationship, dict) or relationship.get("Type") != relationship_type:
            continue
        ids = relationship.get("Ids", [])
        related_ids.extend(str(identifier) for identifier in ids if identifier)
    return related_ids


def _extract_block_text(
    block: dict[str, Any], blocks_by_id: dict[str, dict[str, Any]]
) -> str:
    text_parts: list[str] = []
    for child_id in _get_related_ids(block, "CHILD"):
        child = blocks_by_id.get(child_id)
        if child is None:
            continue
        block_type = child.get("BlockType")
        if block_type == "WORD" and child.get("Text"):
            text_parts.append(str(child["Text"]))
        if block_type == "SELECTION_ELEMENT" and child.get("SelectionStatus") == "SELECTED":
            text_parts.append("SELECTED")
    return " ".join(text_parts).strip()


def _build_table(
    cells: list[dict[str, Any]], blocks_by_id: dict[str, dict[str, Any]]
) -> list[list[str]]:
    if not cells:
        return []
    max_row = max(int(cell.get("RowIndex", 0)) for cell in cells)
    max_column = max(int(cell.get("ColumnIndex", 0)) for cell in cells)
    table = [["" for _ in range(max_column)] for _ in range(max_row)]
    for cell in cells:
        row_index = int(cell.get("RowIndex", 0)) - 1
        column_index = int(cell.get("ColumnIndex", 0)) - 1
        if row_index >= 0 and column_index >= 0:
            table[row_index][column_index] = _extract_block_text(cell, blocks_by_id)
    return table


def _format_form_section(fields: list[FormField]) -> list[str]:
    if not fields:
        return ["FORMULÁRIOS", "Nenhum par chave-valor foi encontrado."]
    values = [f"{field.key}: {field.value or 'Sem valor identificado'}" for field in fields]
    return ["FORMULÁRIOS", "\n".join(values)]


def _format_table_section(tables: list[list[list[str]]]) -> list[str]:
    if not tables:
        return ["TABELAS", "Nenhuma tabela foi encontrada."]
    formatted_tables: list[str] = []
    for index, table in enumerate(tables, start=1):
        rows = [" | ".join(row) for row in table]
        formatted_tables.append(f"Tabela {index}\n" + "\n".join(rows))
    return ["TABELAS", "\n\n".join(formatted_tables)]
