"""Configuração central, carregada do .env."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    database_path: str = os.getenv("DATABASE_PATH", str(ROOT.parent / "databases" / "sihrd9.duckdb"))
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")

    sql_model: str = os.getenv("SQL_MODEL", "gpt-6-luna")
    # Modelo para redigir a resposta final — tarefa mais leve.
    answer_model: str = os.getenv("ANSWER_MODEL", "gpt-6-luna")
    semantic_planning: bool = os.getenv("SQL_SEMANTIC_PLAN", "0") == "1"
    granularity_check: bool = os.getenv("SQL_GRANULARITY_CHECK", "0") == "1"
    semantic_check: bool = os.getenv("SQL_SEMANTIC_CHECK", "0") == "1"

    # Só o roteador de pedidos em linguagem natural dos painéis.
    dashboard_decisions: bool = os.getenv("DASHBOARD_DECISIONS", "1") == "1"

    schema_file: Path = ROOT / "knowledge" / "sihrd9.yaml"
    ground_truth_file: Path = ROOT / "eval" / "ground_truth.yaml"

    # Teto de linhas devolvidas ao LLM para ele interpretar.
    max_rows_to_llm: int = int(os.getenv("MAX_ROWS_TO_LLM", "50"))
    # LIMIT injetado em queries sem agregação.
    default_limit: int = int(os.getenv("DEFAULT_LIMIT", "100"))
    # Timeout duro de execução, em segundos.
    query_timeout_s: int = int(os.getenv("QUERY_TIMEOUT_S", "120"))
    # Onde ficam os temas de investigação. Um JSON por tema.
    themes_dir: str = os.getenv("THEMES_DIR", "data/temas")
    # Conversas salvas. Rascunho, não artefato — ver src/chats/models.py.
    chats_dir: str = os.getenv("CHATS_DIR", "data/chats")
    # Painéis: mostradores com filtros, o oposto do tema. Ver src/paineis/models.py.
    dashboards_dir: str = os.getenv("DASHBOARDS_DIR", "data/paineis")
    # Tentativas de auto-correção após erro de SQL.
    max_repair_attempts: int = int(os.getenv("MAX_REPAIR_ATTEMPTS", "2"))


settings = Settings()
