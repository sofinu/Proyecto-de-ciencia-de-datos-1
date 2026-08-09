"""Funciones de limpieza reutilizables: locale numérico y normalización geográfica.

Ninguna función de este módulo imputa valores faltantes ni elimina outliers:
solo corrige representación (texto -> número, texto -> forma estandarizada).
Las decisiones de imputación/eliminación se documentan y aplican explícitamente
en el notebook, nunca de forma implícita dentro de una función genérica.
"""
from __future__ import annotations

import re
import unicodedata

import pandas as pd

# ---------------------------------------------------------------------------
# 1. Locale numérico (miles / decimales)
# ---------------------------------------------------------------------------


def detect_number_locale(series: pd.Series) -> dict:
    """Infiere, con evidencia, si una columna de texto numérico usa
    coma o punto como separador de miles y cuál como separador decimal.

    Estrategia (evidencia observable, no un supuesto):
      1. Si existen valores con AMBOS separadores (p. ej. "3,275.3"), el que
         aparece primero en el texto es el separador de miles y el segundo
         es el decimal (regla universal: los miles siempre preceden al decimal).
      2. Si solo existe un separador en toda la columna, se usa el número de
         dígitos que le siguen: agrupaciones de miles casi siempre dejan
         exactamente 3 dígitos después del separador (p. ej. "1.440", "2,450");
         un separador decimal deja un número de dígitos variable, típicamente 1-2.

    Devuelve un diccionario con la decisión y la evidencia usada, para que
    quede documentada en el notebook (no se aplica nada automáticamente).
    """
    s = series.dropna().astype(str)
    s = s[s.str.strip() != ""]
    has_comma = s.str.contains(",", regex=False)
    has_dot = s.str.contains(".", regex=False)
    both = s[has_comma & has_dot]
    only_comma = s[has_comma & ~has_dot]
    only_dot = s[~has_comma & has_dot]

    evidence = {
        "n_valores": len(s),
        "n_con_ambos_separadores": len(both),
        "n_solo_coma": len(only_comma),
        "n_solo_punto": len(only_dot),
    }

    thousands, decimal, regla = None, None, None

    if len(both) > 0:
        first_sep = both.str.extract(r"^[^,.]*([,.])")[0]
        counts = first_sep.value_counts()
        sep_first = counts.idxmax()
        thousands, decimal = (sep_first, "." if sep_first == "," else ",")
        regla = "valores con ambos separadores: el primero en aparecer es el de miles"
        evidence["orden_separadores"] = counts.to_dict()
    elif len(only_comma) >= len(only_dot) and len(only_comma) > 0:
        digits_after = only_comma.str.extract(r",(\d+)$")[0].str.len()
        moda = digits_after.mode()
        moda_val = int(moda.iloc[0]) if not moda.empty else None
        if moda_val == 3 and (digits_after == 3).mean() > 0.9:
            thousands, decimal = ",", "."
            regla = "solo coma presente, con 3 dígitos consistentes tras la coma -> separador de miles"
        else:
            thousands, decimal = ".", ","
            regla = "solo coma presente, con número variable de dígitos tras la coma -> separador decimal"
        evidence["digitos_tras_separador_moda"] = moda_val
    elif len(only_dot) > 0:
        digits_after = only_dot.str.extract(r"\.(\d+)$")[0].str.len()
        moda = digits_after.mode()
        moda_val = int(moda.iloc[0]) if not moda.empty else None
        if moda_val == 3 and (digits_after == 3).mean() > 0.9:
            thousands, decimal = ".", ","
            regla = "solo punto presente, con 3 dígitos consistentes tras el punto -> separador de miles"
        else:
            thousands, decimal = ",", "."
            regla = "solo punto presente, con número variable de dígitos tras el punto -> separador decimal"
        evidence["digitos_tras_separador_moda"] = moda_val
    else:
        regla = "no se encontraron separadores; se asume que ya es numérico o está vacío"

    return {"thousands": thousands, "decimal": decimal, "regla": regla, "evidencia": evidence}


def parse_locale_numeric(series: pd.Series, thousands: str | None, decimal: str | None) -> pd.Series:
    """Convierte una columna de texto a float usando el separador de miles/decimal indicado."""
    s = series.astype(str).str.strip()
    if thousands:
        s = s.str.replace(re.escape(thousands), "", regex=True)
    if decimal and decimal != ".":
        s = s.str.replace(re.escape(decimal), ".", regex=True)
    return pd.to_numeric(s, errors="coerce")


def validate_numeric_conversion(raw: pd.Series, parsed: pd.Series, n_samples: int = 5) -> pd.DataFrame:
    """Genera una tabla antes/después para inspección manual de una conversión de locale."""
    idx = raw.dropna().sample(min(n_samples, raw.dropna().shape[0]), random_state=42).index
    return pd.DataFrame({"crudo": raw.loc[idx], "parseado": parsed.loc[idx]})


# ---------------------------------------------------------------------------
# 2. Normalización de texto / categorías geográficas
# ---------------------------------------------------------------------------


def strip_accents(text) -> str:
    if pd.isna(text):
        return text
    nfkd = unicodedata.normalize("NFKD", str(text))
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def normalize_geo(text) -> str:
    """Estandariza un nombre de departamento/municipio: sin tildes, mayúsculas,
    sin caracteres especiales, sin espacios repetidos. No corrige homónimos
    ni nombres completamente distintos (ver `GEO_CROSSWALK`).
    """
    if pd.isna(text):
        return text
    t = strip_accents(str(text)).upper().strip()
    t = re.sub(r"[^A-Z0-9\s]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


# Casos donde la normalización automática (tildes/mayúsculas/espacios) NO basta
# porque las fuentes usan nombres semánticamente distintos para el mismo territorio.
# Se aplica DESPUÉS de `normalize_geo`, sobre el valor ya normalizado.
GEO_DEPARTAMENTO_CROSSWALK: dict[str, str] = {
    "ARCHIPIELAGO DE SAN ANDRES PROVIDENCIA Y SANTA CATALINA": "SAN ANDRES Y PROVIDENCIA",
}


def apply_geo_crosswalk(normalized_series: pd.Series, crosswalk: dict[str, str]) -> pd.Series:
    return normalized_series.replace(crosswalk)


def build_geo_crosswalk_audit(df: pd.DataFrame, col: str, source_name: str,
                               crosswalk: dict[str, str] | None = None) -> pd.DataFrame:
    """Genera, de forma reproducible a partir de los datos (no a mano), la tabla
    auditable de equivalencias geográficas: fuente | valor_original | valor_normalizado
    | valor_estandar | tipo_cambio | justificación.

    Solo incluye valores que efectivamente cambian (se omiten los que ya eran
    limpios). Distingue cambios puramente ortográficos/de formato (resueltos por
    `normalize_geo`) de equivalencias semánticas (resueltas por `crosswalk`,
    p. ej. cuando dos fuentes nombran el mismo territorio de forma distinta).
    """
    crosswalk = crosswalk or {}
    raw_values = df[col].dropna().unique()
    rows = []
    for raw in raw_values:
        normalizado = normalize_geo(raw)
        es_semantico = normalizado in crosswalk
        estandar = crosswalk.get(normalizado, normalizado)
        sin_cambio = (raw.strip().upper() == normalizado) and not es_semantico
        if sin_cambio:
            continue
        if es_semantico:
            tipo_cambio = "semántico (equivalencia manual)"
            justificacion = "Mismo territorio referido con un nombre institucional distinto entre fuentes; no resoluble con normalización de texto"
        else:
            tipo_cambio = "ortográfico/formato (automático)"
            justificacion = "Diferencia de mayúsculas, tildes, espacios o caracteres especiales respecto al valor normalizado; no cambia el significado"
        rows.append({
            "fuente": source_name, "valor_original": raw, "valor_normalizado": normalizado,
            "valor_estandar": estandar, "tipo_cambio": tipo_cambio, "justificación": justificacion,
        })
    return pd.DataFrame(rows).sort_values(["tipo_cambio", "valor_estandar"]).reset_index(drop=True)


# ---------------------------------------------------------------------------
# 3. Duplicados
# ---------------------------------------------------------------------------


def one_hot_encode_column(series: pd.Series, prefix: str) -> pd.DataFrame:
    """One-hot encoding reproducible (categorías ordenadas alfabéticamente) para
    variables nominales de baja cardinalidad. No usar en variables con cientos o
    miles de categorías (ver `frequency_encode_column`)."""
    dummies = pd.get_dummies(series, prefix=prefix, dummy_na=False)
    return dummies[sorted(dummies.columns)].astype(int)


def frequency_encode_column(series: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Codifica una variable nominal de alta cardinalidad por la frecuencia relativa
    de cada categoría en el propio dataset. No implica ningún orden entre categorías
    (dos categorías con la misma frecuencia reciben el mismo código); es una
    alternativa de baja dimensionalidad al one-hot cuando hay cientos/miles de
    categorías. Devuelve (serie_codificada, tabla_de_frecuencias) para trazabilidad.
    """
    freq = series.value_counts(normalize=True)
    return series.map(freq), freq


def drop_exact_duplicates(df: pd.DataFrame) -> tuple[pd.DataFrame, int, pd.DataFrame]:
    """Elimina únicamente duplicados exactos (fila completa idéntica).

    Devuelve (df_sin_duplicados, n_eliminados, filas_duplicadas_originales)
    para poder documentar exactamente qué se eliminó.
    """
    mask_dup = df.duplicated(keep="first")
    duplicated_rows = df[df.duplicated(keep=False)]
    df_clean = df[~mask_dup].copy()
    return df_clean, int(mask_dup.sum()), duplicated_rows
