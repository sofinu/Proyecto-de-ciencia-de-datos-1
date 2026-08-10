# Proyecto de Ciencia de Datos: EVA + IDEAM

## 1. Descripción del proyecto

Este proyecto aborda la calidad, limpieza y preparación de datos agrícolas y climáticos de Colombia como insumo para un futuro análisis integrado. Se trabaja con dos fuentes públicas oficiales: producción agropecuaria municipal (EVA) y normales climatológicas por estación meteorológica (IDEAM), con el objetivo de dejarlas auditadas, normalizadas y trazables antes de cualquier integración o modelado posterior.

El trabajo corresponde al **Taller Práctico de Limpieza e Integración de Datos** (Unidad 2) y se centra en la etapa de auditoría y preparación: no incluye todavía la integración definitiva de las dos fuentes ni modelado predictivo.

## 2. Fuentes de datos

| Fuente | Entidad | Descripción | Cobertura | Uso dentro del proyecto |
|---|---|---|---|---|
| **EVA** — Evaluaciones Agropecuarias Municipales | Ministerio de Agricultura (datos.gov.co) | Área sembrada, área cosechada, producción y rendimiento por municipio, cultivo y periodo | 2006–2018, 206.068 registros, 17 variables originales | Fuente principal: análisis y preparación agrícola |
| **IDEAM** — Normales Climatológicas de Colombia | Instituto de Hidrología, Meteorología y Estudios Ambientales | Precipitación, temperatura, humedad relativa, evaporación, brillo solar y ubicación por estación meteorológica | Normales de 30 años (1961–1990 a 1991–2020), 16.760 registros tras limpieza, 24 variables originales | Fuente climática, preparada para una futura integración con EVA |

## 3. Objetivo de esta etapa

Esta etapa corresponde a la **auditoría de calidad, limpieza y preparación** de EVA e IDEAM: evaluación de completitud y consistencia, corrección de formato, normalización, tratamiento documentado de valores faltantes y codificación preparatoria. La integración definitiva entre ambas fuentes queda para una etapa posterior.

## 4. Pipeline de datos

```
Datos originales (data/raw/)
   → Auditoría (completitud, duplicados, tipos, rangos)
   → Limpieza (locale numérico, duplicados exactos)
   → Normalización (geográfica y categórica)
   → Tratamiento de faltantes
   → Detección de inconsistencias (flags de calidad)
   → Codificación preparatoria
   → Validación automática
   → Datasets limpios (data/interim/)
   → Preparación para integración (pendiente)
```

## 5. Principales transformaciones

- Corrección de locale numérico (EVA: miles `.`/decimal `,`; IDEAM: miles `,`/decimal `.`, opuesto).
- Normalización geográfica (`DEPARTAMENTO`, `MUNICIPIO`) y categórica (grupo, subgrupo, cultivo, estado físico, ciclo de cultivo).
- Eliminación de 1 duplicado exacto en IDEAM; confirmación de 0 duplicados en EVA.
- Tratamiento documentado de valores faltantes (sin imputación automática por media/mediana/moda).
- Flags de calidad para anomalías conservadas sin modificar.
- Variables derivadas: columnas `_num` (numéricas corregidas) y `RENDIMIENTO_CALCULADO`/`ERROR_RENDIMIENTO_*`.
- Codificación categórica preparatoria (one-hot y frequency encoding) en archivos separados.

## 6. Resultados y hallazgos de calidad

| Hallazgo | Resultado | Tratamiento |
|---|---|---|
| `MUNICIPIO` faltante | 1 caso | Recuperado de forma determinística mediante `CÓD. MUN.` |
| `Rendimiento` no definido | 3.433 casos (Área Cosechada = 0 y Producción = 0) | Conservado como `NaN`; no imputado |
| `NOMBRE CIENTIFICO` faltante | 2.857 casos | Conservado como `NaN`; sin regla confiable para inferirlo |
| Área Sembrada = 0 con Producción > 0 | 557 casos | Conservados; marcados con `FLAG_AREA_SEMBRADA_CERO_PRODUCCION_POSITIVA` |
| Área Cosechada > Área Sembrada | 65 casos | Conservados; marcados con `FLAG_AREA_COSECHADA_MAYOR_SEMBRADA` |
| Rendimiento reportado vs. calculado | 25.745 casos con discrepancia > 1% de tolerancia | Valor reportado conservado; marcado con `FLAG_RENDIMIENTO_INCONSISTENTE` |
| Año 2006 en EVA | Cobertura parcial (solo periodo `2006B`) | Conservado; documentado como limitación de cobertura |

Estos hallazgos se documentan como casos que requieren conocimiento de dominio o análisis posterior, no como errores confirmados de los datos.

## 7. Integración EVA + IDEAM

**No se ha ejecutado todavía.** El pipeline deja ambas fuentes normalizadas y con una llave geográfica candidata (`DEPARTAMENTO_NORMALIZADO` + `MUNICIPIO_NORMALIZADO`), pero antes de un merge metodológicamente válido es necesario resolver:

- correspondencia entre estaciones IDEAM y municipios EVA (24,16% de los municipios EVA no tienen estación identificada);
- cardinalidad de la relación estación–municipio (no es 1:1: varios municipios tienen múltiples estaciones);
- estrategia de agregación cuando existan múltiples estaciones por municipio;
- alineación temporal, dado que EVA reporta observaciones anuales y IDEAM reporta normales climatológicas de periodos de 30 años.

## 8. Estructura del repositorio

```
proyecto ciencia de datos/
├── data/
│   ├── raw/          # fuentes originales (EVA, IDEAM) — no versionado en Git
│   ├── interim/       # datasets limpios y features codificadas — no versionado en Git
│   └── processed/     # reservado para el dataset integrado (aún no generado)
├── notebooks/
│   └── 01_data_quality_cleaning_pipeline.ipynb
├── src/
│   ├── data_loading.py
│   ├── cleaning.py
│   └── validation.py
├── docs/
│   ├── data_quality_report.md
│   ├── data_cleaning_log.md
│   └── bitacoras/
├── .gitignore
└── README.md
```

## 9. Reproducibilidad

- Python 3 con `pandas` y `numpy` (más `pathlib`/`re` de la librería estándar).
- Notebook principal: `notebooks/01_data_quality_cleaning_pipeline.ipynb`, ejecutable de punta a punta desde `data/raw/`.
- Datasets generados en `data/interim/`: `eva_clean.csv`, `ideam_clean.csv`, `eva_features_encoded.csv`, `ideam_features_encoded.csv`.
- Control de versiones con Git.
- Validaciones automáticas (`assert`) al final del notebook sobre estructura, calidad, missingness, integridad y flags.

## 10. Estado actual

| Componente | Estado |
|---|---|
| Auditoría de calidad | Completado |
| Limpieza | Completado |
| Tratamiento de faltantes | Completado |
| Normalización | Completado |
| Codificación preparatoria | Completado |
| Validaciones | Completado |
| Control de versiones Git | Completado |
| DVC | No implementado / documentado como limitación |
| Integración EVA + IDEAM | Pendiente |

## 11. Limitaciones y trabajo futuro

- Definir la correspondencia geográfica estación–municipio.
- Resolver la alineación temporal entre observaciones anuales (EVA) y normales climatológicas de 30 años (IDEAM).
- Diseñar la estrategia de agregación cuando un municipio tiene múltiples estaciones.
- Profundizar el análisis de dominio de los hallazgos de calidad (secciones 6).
- Ejecutar la integración final EVA + IDEAM una vez resuelto lo anterior.

## 12. Fuentes

- EVA — Evaluaciones Agropecuarias Municipales, Ministerio de Agricultura (datos.gov.co).
- IDEAM — Normales Climatológicas de Colombia, Instituto de Hidrología, Meteorología y Estudios Ambientales.
