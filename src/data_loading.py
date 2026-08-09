"""Carga de las fuentes crudas del proyecto (EVA e IDEAM).

Todas las rutas son relativas a la raíz del repositorio (usando `pathlib`),
para que el pipeline sea reproducible en cualquier máquina.
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
INTERIM_DIR = PROJECT_ROOT / "data" / "interim"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

EVA_RAW_FILENAME = "Evaluaciones_Agropecuarias_Municipales_EVA_20260809.csv"
IDEAM_RAW_FILENAME = "Normales_Climatológicas_de_Colombia_20260809.csv"


def clean_header(col: str) -> str:
    """Colapsa saltos de línea y espacios repetidos embebidos en un nombre de columna."""
    return re.sub(r"\s+", " ", col.replace("\n", " ")).strip()


def load_raw_csv(filename: str, raw_dir: Path = RAW_DIR) -> tuple[pd.DataFrame, dict[str, str]]:
    """Carga un CSV crudo como texto (dtype=str) y limpia únicamente los encabezados.

    Se carga todo como texto porque EVA e IDEAM usan convenciones numéricas
    de locale distintas y opuestas (ver `src/cleaning.py::detect_number_locale`);
    forzar la inferencia automática de tipos de pandas en esta etapa produciría
    columnas numéricas mal interpretadas de forma silenciosa (p. ej. AÑO="2.006"
    -> 2.006 en vez de 2006).

    Devuelve el DataFrame y un diccionario {nombre_original: nombre_limpio}
    para trazabilidad.
    """
    path = raw_dir / filename
    df = pd.read_csv(path, encoding="utf-8", dtype=str)
    original_columns = list(df.columns)
    clean_columns = [clean_header(c) for c in original_columns]
    header_map = dict(zip(original_columns, clean_columns))
    df.columns = clean_columns
    return df, header_map


def load_eva_raw(raw_dir: Path = RAW_DIR) -> tuple[pd.DataFrame, dict[str, str]]:
    return load_raw_csv(EVA_RAW_FILENAME, raw_dir)


def load_ideam_raw(raw_dir: Path = RAW_DIR) -> tuple[pd.DataFrame, dict[str, str]]:
    return load_raw_csv(IDEAM_RAW_FILENAME, raw_dir)
