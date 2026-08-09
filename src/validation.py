"""Funciones de auditoría de calidad: completitud, unicidad, consistencia y validez.

Estas funciones solo diagnostican; no modifican los datos. Cada una devuelve
una tabla (DataFrame) o un diccionario de evidencia para documentar en el
notebook y en `docs/data_quality_report.md`.
"""
from __future__ import annotations

import pandas as pd


def completeness_report(df: pd.DataFrame) -> pd.DataFrame:
    """Tabla variable | nulos | porcentaje_nulos, ordenada de mayor a menor."""
    nulos = df.isna().sum()
    porcentaje = (nulos / len(df) * 100).round(3)
    out = pd.DataFrame({"variable": nulos.index, "nulos": nulos.values, "porcentaje_nulos": porcentaje.values})
    return out.sort_values("porcentaje_nulos", ascending=False).reset_index(drop=True)


def exact_duplicates_report(df: pd.DataFrame) -> dict:
    n_exact = int(df.duplicated().sum())
    return {"duplicados_exactos": n_exact, "porcentaje": round(100 * n_exact / len(df), 4)}


def key_cardinality_report(df: pd.DataFrame, code_col: str, name_col: str) -> dict:
    """Evalúa si `code_col` es una llave 1:1 respecto a `name_col`.

    Relevante para decidir si un código (municipal, de estación, etc.) es
    confiable como identificador único antes de usarlo como llave de integración.
    """
    code_to_name = df.groupby(code_col)[name_col].nunique()
    name_to_code = df.groupby(name_col)[code_col].nunique()
    return {
        "n_codigos_unicos": df[code_col].nunique(),
        "n_nombres_unicos": df[name_col].nunique(),
        "codigos_con_mas_de_1_nombre": int((code_to_name > 1).sum()),
        "nombres_con_mas_de_1_codigo": int((name_to_code > 1).sum()),
        "codigo_es_llave_limpia": bool((code_to_name <= 1).all()),
    }


def eva_domain_validity(df: pd.DataFrame, area_sembrada: str, area_cosechada: str,
                         produccion: str, anio: str) -> dict:
    """Reglas de dominio para EVA sobre columnas YA convertidas a numéricas."""
    return {
        "area_sembrada_negativa": int((df[area_sembrada] < 0).sum()),
        "area_cosechada_negativa": int((df[area_cosechada] < 0).sum()),
        "produccion_negativa": int((df[produccion] < 0).sum()),
        "area_sembrada_cero": int((df[area_sembrada] == 0).sum()),
        "area_cosechada_mayor_a_sembrada": int((df[area_cosechada] > df[area_sembrada]).sum()),
        "anio_min": float(df[anio].min()),
        "anio_max": float(df[anio].max()),
        "anio_fuera_de_rango_2006_2018": int(((df[anio] < 2006) | (df[anio] > 2018)).sum()),
    }


def ideam_coordinate_validity(df: pd.DataFrame, lat_col: str, lon_col: str) -> dict:
    """Colombia continental + insular: lat aprox. [-4.3, 13.5], lon aprox. [-82, -66.8]."""
    lat = pd.to_numeric(df[lat_col], errors="coerce")
    lon = pd.to_numeric(df[lon_col], errors="coerce")
    fuera = ((lat < -4.3) | (lat > 13.5) | (lon < -82.0) | (lon > -66.8)).sum()
    return {
        "lat_min": float(lat.min()), "lat_max": float(lat.max()),
        "lon_min": float(lon.min()), "lon_max": float(lon.max()),
        "coordenadas_fuera_de_bbox_colombia": int(fuera),
    }


def rendimiento_consistency_report(df: pd.DataFrame, area_cosechada: str, produccion: str,
                                    rendimiento: str, tolerances=(0.01, 0.05, 0.10)) -> tuple[pd.DataFrame, dict]:
    """Audita (sin corregir) si `rendimiento` es consistente con `producción / área_cosechada`.

    Solo se evalúa sobre filas con área_cosechada > 0 y producción/rendimiento no nulos
    (fuera de ese subconjunto la comparación no está definida). Devuelve el detalle
    por fila (con columnas auxiliares) y un resumen por nivel de tolerancia relativa.
    """
    mask = (df[area_cosechada] > 0) & df[produccion].notna() & df[rendimiento].notna()
    detail = df.loc[mask, [area_cosechada, produccion, rendimiento]].copy()
    detail["rendimiento_calculado"] = detail[produccion] / detail[area_cosechada]
    detail["diff_abs"] = (detail["rendimiento_calculado"] - detail[rendimiento]).abs()
    detail["diff_rel"] = detail["diff_abs"] / detail[rendimiento].replace(0, pd.NA)

    summary_rows = []
    for tol in tolerances:
        consistente = (detail["diff_rel"] <= tol) | (detail["diff_abs"] <= 0.01)
        summary_rows.append({
            "tolerancia_relativa": f"{tol*100:.0f}%",
            "consistentes": int(consistente.sum()),
            "discrepantes": int((~consistente).sum()),
            "pct_consistentes": round(100 * consistente.mean(), 2),
        })
    summary = {
        "n_evaluados": int(mask.sum()),
        "tabla_tolerancias": pd.DataFrame(summary_rows),
        "diff_abs_mediana": float(detail["diff_abs"].median()),
        "diff_abs_media": float(detail["diff_abs"].mean()),
    }
    return detail, summary


def ideam_parameter_summary(df: pd.DataFrame, param_col: str, annual_col: str, month_cols: list[str]) -> pd.DataFrame:
    """Resumen descriptivo por PARÁMETRO climático: min/max/mediana/% ceros/negativos,
    tanto sobre el valor anual como sobre los 12 valores mensuales.
    No aplica ningún criterio de limpieza; es solo diagnóstico para clasificar
    manualmente cada parámetro como plausible / sospechoso / imposible.
    """
    rows = []
    for param, sub in df.groupby(param_col):
        anual = sub[annual_col]
        mensual = sub[month_cols].to_numpy().ravel()
        mensual = mensual[pd.notna(mensual)]
        rows.append({
            "PARÁMETRO": param,
            "n": len(sub),
            "anual_min": float(anual.min()),
            "anual_max": float(anual.max()),
            "anual_mediana": float(anual.median()),
            "anual_pct_cero": round(100 * (anual == 0).mean(), 2),
            "anual_negativos": int((anual < 0).sum()),
            "mensual_min": float(mensual.min()) if len(mensual) else None,
            "mensual_max": float(mensual.max()) if len(mensual) else None,
            "mensual_negativos": int((mensual < 0).sum()) if len(mensual) else 0,
        })
    return pd.DataFrame(rows).sort_values("PARÁMETRO").reset_index(drop=True)


def stations_per_municipio_distribution(df: pd.DataFrame, dep_col: str, muni_col: str, code_col: str) -> tuple[pd.Series, pd.Series]:
    """Cuenta estaciones (códigos únicos) por municipio y las agrupa en baldes 1/2/3/4+.
    Necesario para diseñar (en una fase posterior) la estrategia de agregación
    estación->municipio; aquí solo se diagnostica, no se agrega nada todavía.
    """
    per_muni = df.groupby([dep_col, muni_col])[code_col].nunique()
    buckets = pd.cut(per_muni, bins=[0, 1, 2, 3, per_muni.max()], labels=["1", "2", "3", "4+"])
    return per_muni, buckets.value_counts().sort_index()


def _is_complete_key(key: tuple) -> bool:
    return all(pd.notna(part) for part in key)


def geo_overlap_report(keys_a: set, keys_b: set) -> dict:
    """Evalúa cobertura de un conjunto de llaves geográficas (departamento, municipio)
    normalizadas entre dos fuentes, sin ejecutar ningún merge.

    Las llaves incompletas (con algún componente nulo, p. ej. un municipio sin
    resolver todavía) se excluyen de la comparación y se reportan aparte,
    en vez de romper la comparación o mezclarse silenciosamente.
    """
    incompletas_a = {k for k in keys_a if not _is_complete_key(k)}
    incompletas_b = {k for k in keys_b if not _is_complete_key(k)}
    keys_a = keys_a - incompletas_a
    keys_b = keys_b - incompletas_b

    inter = keys_a & keys_b
    return {
        "n_llaves_fuente_a": len(keys_a),
        "n_llaves_fuente_b": len(keys_b),
        "n_incompletas_excluidas_a": len(incompletas_a),
        "n_incompletas_excluidas_b": len(incompletas_b),
        "n_interseccion": len(inter),
        "cobertura_sobre_a_pct": round(100 * len(inter) / len(keys_a), 2) if keys_a else 0.0,
        "cobertura_sobre_b_pct": round(100 * len(inter) / len(keys_b), 2) if keys_b else 0.0,
        "solo_en_a": sorted(keys_a - keys_b),
        "solo_en_b": sorted(keys_b - keys_a),
    }
