# Reporte de Calidad de Datos — EVA e IDEAM

**Proyecto:** Pipeline de limpieza e integración de datos — EVA (Evaluaciones Agropecuarias Municipales) + IDEAM (Normales Climatológicas de Colombia)
**Fase documentada:** Fase 2 — Auditoría de calidad y estandarización, **revisión senior** (unificada junto con la Fase 3 en `notebooks/01_data_quality_cleaning_pipeline.ipynb`)
**Estado:** no se ha ejecutado imputación de valores faltantes, ni integración EVA+IDEAM, ni agregación de estaciones a municipio, ni escalamiento/codificación. Este reporte refleja exactamente las cifras y conclusiones producidas por el notebook (verificado celda por celda; 0 errores de ejecución, 9/9 validaciones automáticas pasadas).

---

## 1. Fuentes auditadas

| Fuente | Archivo canónico (`data/raw/`) | Filas | Columnas | Cobertura temporal |
|---|---|---|---|---|
| EVA | `Evaluaciones_Agropecuarias_Municipales_EVA_20260809.csv` | 206.068 | 17 | 2006–2018 (ver limitación de metadata, sección 5) |
| IDEAM | `Normales_Climatológicas_de_Colombia_20260809.csv` | 16.761 (16.760 tras eliminar 1 duplicado exacto) | 24 | Normales de 30 años: 1961-1990, 1971-2000, 1981-2010, 1991-2020 |

**Selección de copia canónica de EVA:** existían dos copias idénticas (MD5 `be429d69f97cd0bc3783c2e8b29461c6`) en el escritorio del proyecto; se seleccionó la más reciente como fuente canónica en `data/raw/`. Los archivos originales del escritorio no se modificaron.

---

## 2. Completitud

### EVA (datos crudos)

| variable | nulos | % nulos |
|---|---|---|
| Rendimiento (t/ha) | 3.433 | 1,666 |
| NOMBRE CIENTIFICO | 2.857 | 1,387 |
| MUNICIPIO | 1 | 0,0005 |
| resto de las 14 columnas | 0 | 0 |

### IDEAM (datos crudos)

0 valores nulos en las 24 columnas. Sin sentinelas de faltante disfrazados de texto.

---

## 3. Unicidad (duplicados)

| Fuente | Duplicados exactos | Acción |
|---|---|---|
| EVA | 0 | Ninguna |
| IDEAM | 1 (código `23055040`, periodo `1981-2010`, `PRECIPITACIÓN`) | Eliminada la segunda ocurrencia (16.761 → 16.760) |

---

## 4. Locale numérico (formato de miles/decimales)

EVA e IDEAM usan convenciones **opuestas**, detectadas automáticamente por columna (evidencia: orden de separadores u número de dígitos tras el separador presente):

| Fuente | Miles | Decimal |
|---|---|---|
| EVA | `.` | `,` |
| IDEAM | `,` | `.` |

Columnas corregidas (originales conservadas, nuevas columnas `_num`): `AÑO`, `Área Sembrada (ha)`, `Área Cosechada (ha)`, `Producción (t)`, `Rendimiento (t/ha)` (EVA); `ALTITUD (m)`, `LONGITUD`, `LATITUD`, `ENE`...`DIC`, `ANUAL` (IDEAM). `AÑO` pasó del rango erróneo (~2,006–2,018) al rango correcto **2006–2018**.

---

## 5. Investigación del año 2006 (discrepancia vs. metadata "2007–2018")

| Métrica | 2006 | Resto (2007-2018) |
|---|---|---|
| Registros | 4.072 (1,98%) | 202.996 |
| Municipios distintos | 970 | 1.018 |
| Cultivos distintos | 55 | 223 |
| Valores de `PERIODO` | únicamente `"2006B"` | `A`/`B`/anual, según año |
| Municipios de 2006 que continúan en 2007 | 970 de 970 (100%) | — |

**Evidencia:** 2006 solo tiene datos del segundo semestre (`2006B`), con apenas el 25% de los cultivos que aparecen en el resto de la serie, y un volumen ~26% del de un año típico (2007 tiene 15.483 registros). El 100% de sus municipios continúan reportando en 2007, descartando que sean registros de prueba o espurios.

**Conclusión:** 2006 es un **año real pero parcial** (probable inicio del sistema de reporte a mitad de año). Esto explica razonablemente la discrepancia con la metadata externa ("2007–2018"), que aparentemente describe solo los años con cobertura completa.
**Decisión:** se **conserva** 2006 (no se excluye), documentado como limitación de cobertura/metadata. Cualquier análisis por año debe considerar que 2006 no es comparable en volumen ni cobertura de cultivos con el resto de la serie.

---

## 6. Auditoría matemática: `Rendimiento` vs. `Producción / Área Cosechada`

Evaluado sobre 201.706 registros (Área Cosechada > 0, Producción y Rendimiento no nulos; 98% de EVA):

| Tolerancia relativa | % consistentes |
|---|---|
| 1% | 87,24% |
| 5% | 93,78% |
| 10% | 96,07% |

Diferencia absoluta mediana = 0 t/ha; media ≈ 0,13 t/ha. Las discrepancias más extremas ocurren en registros de área/producción muy pequeñas (artefacto de escala/redondeo, no necesariamente error).

**Decisión:** se audita, **no se corrige** `Rendimiento` con el valor calculado. Queda documentado como insumo para la Fase 3.

---

## 7. `Área Cosechada > Área Sembrada` (65 registros, 0,03%)

**Corrección respecto a la versión anterior de este reporte:** se retira la calificación "agronómicamente plausible" (no tenía evidencia de respaldo). Evidencia recogida ahora:

- 75% de los casos son `YUCA` (52%) o `ÑAME` (23%) — cultivos de raíz con hábito de cosecha extendida.
- 55% ocurre en el departamento de `SUCRE`.
- 92% ocurre en 2009-2010.
- Diferencias absolutas: 1–497 ha (mediana 24 ha); diferencias relativas hasta 938% del área sembrada.

**Conclusión: comportamiento posiblemente válido pero que requiere conocimiento de dominio agrícola/institucional.** No se califica como error evidente (hay explicación agronómica plausible para la mayoría) ni como resuelto (la concentración departamental/temporal de 2009-2010 en Sucre no tiene explicación confirmada).
**Decisión:** no se modifican ni eliminan. Hallazgo abierto.

---

## 8. `Área Sembrada = 0` (721 registros, 0,35%)

| Condición | Cantidad | % |
|---|---|---|
| Área Cosechada = 0 | 720 | 99,86 |
| Área Cosechada > 0 | 1 | 0,14 |
| Producción = 0 | 164 | 22,75 |
| **Producción > 0** | **557** | **77,25** |
| Rendimiento no nulo | 698 | 96,81 |
| Rendimiento nulo | 23 | 3,19 |

El hallazgo más relevante: **557 casos (77,25%) tienen `Producción > 0` sin área sembrada ni cosechada registrada.** De esos, 78% son cultivos de ciclo **`TRANSITORIO`** (no `PERMANENTE`), lo que debilita la hipótesis de "cosecha residual de plantación perenne ya establecida". Dominan `HORTALIZA FRESCA` (347 casos).

**Conclusión: inconsistencia no resuelta.** El patrón minoritario (área=0, cosecha=0, producción=0, 22,75%) es coherente con "sin actividad ese periodo". El patrón mayoritario (producción > 0 sin área) no tiene explicación agronómica limpia con la información disponible; podría deberse a un concepto metodológico de "Área Sembrada" distinto al asumido (p. ej. área *nueva* vs. área total en producción), no verificable sin la ficha metodológica oficial de EVA.
**Decisión:** no se eliminan ni corrigen. Hallazgo abierto, prioridad de consulta de dominio.

---

## 9. IDEAM — auditoría por parámetro climático

| PARÁMETRO | Rango anual observado | Clasificación | Evidencia de respaldo |
|---|---|---|---|
| BRILLO SOLAR | 1,10–8,50 h/día | Plausible | 0 negativos, 0 ceros |
| EVAPORACIÓN | 1,20–7,60 mm/día | Plausible | 0 negativos |
| HUMEDAD RELATIVA | 57,30–94,30 % | Plausible | 100% dentro de [0,100] |
| No. DE DIAS CON LLUVIA | 11,70–344,60 días/año | Plausible | Máximo coherente con el Pacífico chocoano |
| PRECIPITACIÓN | 185,70–13.381,50 mm/año | Plausible | Máximo coherente con Chocó (una de las zonas más lluviosas del planeta) |
| TEMPERATURA MEDIA | 6,00–30,40 °C | Plausible | Coherente con gradiente altitudinal andino |
| TEMPERATURA MÁXIMA | 9,30–36,90 °C | Plausible | Ídem |
| TEMPERATURA MÍNIMA | 0,90–26,00 °C anual; 5 valores **mensuales** negativos (mín. -0,7°C) | Plausible, verificado | Los 5 negativos provienen exclusivamente de la estación "Sierra Nevada del Cocuy" (Güicán, Boyacá, >5.000 msnm) |

0 valores clasificados como imposibles o inválidos. 0 filas modificadas o eliminadas.

---

## 10. Consistencia geográfica

### 10.1 `CÓD. MUN.` de EVA — tres niveles

1. **Llave interna de EVA:** válida y limpia (0 códigos con >1 nombre asociado, verificado sobre los 1.105 códigos).
2. **Problema para integración:** no puede usarse como llave EVA–IDEAM porque IDEAM no contiene el mismo identificador (no trae código municipal DANE).
3. **Llave candidata para integración:** `DEPARTAMENTO_NORMALIZADO + MUNICIPIO_NORMALIZADO` — necesaria porque `MUNICIPIO` aislado no es único (67 nombres se repiten en departamentos distintos, homónimos reales).

### 10.2 IDEAM — cardinalidad y distribución de estaciones por municipio

- `CÓDIGO`/`ESTACIÓN` no son 1:1 entre sí (117 códigos con >1 nombre de estación; 280 nombres con >1 código — mayormente variantes de formato/reinstrumentación).
- Distribución de estaciones por municipio: **41,90%** tienen 1 estación, **24,02%** tienen 2, **12,74%** tienen 3, **21,34%** tienen 4 o más (máximo 49, en Bogotá).
- Relación estación↔municipio: **1:N**, estrategia de agregación diferida a la Fase 4.

### 10.3 Tabla de equivalencias geográficas (generada desde los datos, no manual)

| Fuente | Columna | Cambios detectados | Tipo dominante |
|---|---|---|---|
| IDEAM | DEPARTAMENTO | 11 (10 ortográficos + **1 semántico**: "Archipiélago de San Andres..." → "SAN ANDRES Y PROVIDENCIA") | Ortográfico/formato |
| IDEAM | MUNICIPIO | 322 | Ortográfico/formato (100%) |
| EVA | DEPARTAMENTO | 1 (NARIÑO, por descomposición NFKD de la Ñ) | Ortográfico/formato |
| EVA | MUNICIPIO | 18 (por la letra Ñ) | Ortográfico/formato |

`DEPARTAMENTO_NORMALIZADO + MUNICIPIO_NORMALIZADO` se declara explícitamente **clave candidata de integración, no una llave oficial definitiva**. No se aplicó fuzzy matching en ningún punto; el único caso semántico (San Andrés) se resuelve con una entrada manual explícita y auditable.

### 10.4 Cobertura geográfica cruzada (diagnóstico, sin merge)

| Métrica | Resultado |
|---|---|
| Pares (depto, municipio) únicos en EVA | 1.105 |
| Pares (depto, municipio) únicos en IDEAM | 895 |
| Intersección exacta | 838 |
| Cobertura sobre municipios de EVA | 75,84% |
| Cobertura sobre municipios/estaciones de IDEAM | 93,63% |

24,16% de los municipios de EVA (267) no tienen ninguna estación IDEAM propia (verificado que no son variantes de escritura residuales). Combinado con 10.2: la Fase 4 debe resolver tanto la ausencia de estación en ~1 de cada 4 municipios como la agregación cuando hay 2+ estaciones. **No se ejecutó ningún merge.**

---

## 11. Valores faltantes — diagnóstico y decisión

| Variable | Nulos | Mecanismo identificado (verificado sobre el 100% de los casos, no una muestra) | Decisión |
|---|---|---|---|
| `MUNICIPIO` (EVA) | 1 | Recuperable por llave interna: código `27.077` aparece 134 veces más como `BAJO BAUDO` | Completado por lookup determinístico (no es imputación estadística) |
| `Rendimiento (t/ha)` (EVA) | 3.433 (1,67%) | **Faltante estructural/semánticamente no definido: los registros presentan Área Cosechada = 0 y Producción = 0, por lo que el rendimiento no puede determinarse mediante Producción / Área Cosechada.** Verificado: 0 excepciones (0 casos con Área Cosechada>0, 0 casos con Producción>0) sobre el 100% de los 3.433 casos. | Conservar `NaN`; no imputar |
| `NOMBRE CIENTIFICO` (EVA) | 2.857 (1,39%) | Auditoría completa (100% de los casos, no solo los 5 cultivos más frecuentes): 7 cultivos únicos, todos categorías agregadas/multiespecie, **0 excepciones** — ninguno tiene nombre científico registrado en ninguna de las 206.068 filas del dataset | Conservar `NaN`; no usar "Desconocido" |

**Nota metodológica:** la formulación de `Rendimiento` como faltante "estructural, no aleatorio" (usada en la versión anterior de este reporte) fue corregida: esa expresión afirmaba un mecanismo de missingness (MCAR/MAR/MNAR) sin el análisis formal correspondiente. La formulación actual describe únicamente la condición matemática verificada.

---

## 12. Validaciones automáticas (notebook, sección 12)

9 bloques de `assert` verifican: raw intacto en disco, 0 duplicados exactos tras limpieza, tipos numéricos correctos, rango temporal [2006,2018], coordenadas IDEAM dentro del bounding box de Colombia, `CÓD. MUN.` sigue siendo llave 1:1, conteo de filas esperado (EVA=206.068, IDEAM=16.760), columnas de texto originales sin alterar (excepto el `MUNICIPIO` recuperado), y conteos de faltantes exactos. **Las 9 pasaron en la última ejecución.**

---

## 13. Limitaciones metodológicas explícitas

1. **2006 es un año parcial** (solo semestre B, 25% de los cultivos) — no comparable directamente con el resto de la serie.
2. **Compatibilidad temporal EVA↔IDEAM no resuelta:** EVA es anual/semestral; IDEAM son normales de 30 años solapadas entre sí. No existe join año-a-año válido.
3. **Cobertura geográfica parcial:** ~1 de cada 4 municipios de EVA no tiene estación IDEAM propia; de los que sí tienen, 58% tiene 2 o más.
4. **`Área Cosechada > Área Sembrada`** (65 filas) y **`Área Sembrada = 0` con `Producción > 0`** (557 filas) son hallazgos abiertos sin resolución agronómica confirmada.
5. **`Rendimiento` reportado no siempre coincide con `Producción/Área Cosechada` calculado** (discrepancia de 12,76% a tolerancia 1%), sin causa confirmada.
6. **`AO` en IDEAM no es un año**: es un contador de años de observación usado para calcular la normal climatológica.

---

## 14. Próximos pasos

Ver `docs/data_cleaning_log.md` para el detalle transformación por transformación, y la sección 14 ("Auditoría metodológica final") y 15 ("Próximos pasos") del notebook para el balance de la revisión senior y la hoja de ruta de las Fases 3–6.

**Actualización (Fase 3 completada):** los hallazgos #4 y #5 de esta sección (`Área Cosechada > Área Sembrada`, `Área Sembrada=0` con `Producción>0`, discrepancia de `Rendimiento`) ya no están solo documentados: están **marcados con flags de calidad** (`FLAG_AREA_COSECHADA_MAYOR_SEMBRADA`, `FLAG_AREA_SEMBRADA_CERO_PRODUCCION_POSITIVA`, `FLAG_RENDIMIENTO_INCONSISTENTE`) en `data/interim/eva_clean.csv`, generado por `notebooks/01_data_quality_cleaning_pipeline.ipynb`. Los hallazgos #1, #2, #3 y #6 (2006 parcial, incompatibilidad temporal, cobertura geográfica, `AO` de IDEAM) siguen abiertos y pendientes de la Fase 4. Ver `docs/data_cleaning_log.md`, sección "Fase 3", para el detalle completo.
