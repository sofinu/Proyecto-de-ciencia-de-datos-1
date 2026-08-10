# Bitácora de Error #2: Auditoría del Pipeline de Datos

**Proyecto:** Pipeline de limpieza e integración — EVA (Evaluaciones Agropecuarias Municipales) + IDEAM (Normales Climatológicas)
**Fuente de evidencia:** `docs/data_quality_report.md`, `docs/data_cleaning_log.md`, `notebooks/01_data_quality_cleaning_pipeline.ipynb`
**Equipo:** [nombres del equipo]
**Fecha:** [fecha de entrega]

---

## 1. Decisiones de limpieza que generaron resultados inesperados

El pipeline no aplicó una limpieza agresiva: la decisión metodológica dominante fue **no** eliminar ni corregir registros anómalos, sino marcarlos con flags conservando el valor original. Esto en sí mismo es una decisión que afecta la distribución final, en sentido contrario al esperado: en vez de suavizar el dataset eliminando outliers, se conservó su variabilidad real, incluyendo valores atípicos que un análisis descriptivo posterior (medias, percentiles, boxplots) sí reflejará. Si el equipo hubiera eliminado los ~26.000 registros anómalos (12,9% del dataset evaluable), la distribución de `Rendimiento`, `Área Cosechada` y `Producción` habría quedado artificialmente más "limpia".

Las únicas alteraciones reales de la distribución fueron menores y puntuales: **1 duplicado exacto eliminado en IDEAM** (16.761 → 16.760 filas) y **1 valor de `MUNICIPIO` imputado** en EVA por lookup determinístico (código → nombre, no imputación estadística). Ninguna tiene impacto estadístico significativo sobre el dataset completo.

Tres hallazgos de auditoría sí produjeron resultados que no coincidían con lo esperado inicialmente:

- **`Área Sembrada = 0` con `Producción > 0` (557 registros, 0,27% de EVA).** Se esperaba que estos casos correspondieran a "sin actividad ese periodo" (área=0, cosecha=0, producción=0), pero el 77,25% de los registros con área sembrada nula sí reportan producción positiva. El 78% de esos casos son cultivos de ciclo `TRANSITORIO`, lo que descarta la hipótesis inicial de "cosecha residual de plantación perenne". No hay explicación agronómica limpia con la información disponible.

- **`Área Cosechada > Área Sembrada` (65 registros).** Una revisión anterior del equipo había calificado esto como "agronómicamente plausible" sin evidencia de respaldo. Al auditar la concentración de los casos (75% en YUCA/ÑAME, 55% en el departamento de Sucre, 92% en 2009-2010), se determinó que esa calificación era prematura: el patrón es *sugestivo* pero no está confirmado, por lo que se corrigió el lenguaje del reporte a "requiere conocimiento de dominio agrícola/institucional".

- **Discrepancia `Rendimiento` vs. `Producción/Área Cosechada` calculado (25.745 de 201.706 registros evaluables, 12,76% a tolerancia 1%).** Se esperaba una coincidencia casi total dado que el rendimiento debería derivarse matemáticamente de esas dos variables. La magnitud del desajuste indica que el campo `Rendimiento` reportado no siempre proviene de ese cálculo directo, posiblemente por metodologías de reporte distintas entre municipios o periodos.

En los tres casos, la decisión fue marcar con `FLAG_*` conservando el valor original, evitando introducir supuestos no verificables sobre datos institucionales.

---

## 2. Riesgos de sesgo detectados en las fuentes de datos

- **Sesgo de cobertura geográfica.** El 24,16% de los municipios de EVA (267) no tiene ninguna estación IDEAM asociada. De los que sí tienen, la distribución es muy desigual: 41,9% con 1 sola estación y 21,3% con 4 o más (máximo 49, en Bogotá). Un análisis integrado EVA-IDEAM sin corregir esto **subrepresentaría sistemáticamente zonas rurales o de difícil acceso**, sesgando cualquier modelo hacia los municipios mejor instrumentados climatológicamente.

- **Sesgo temporal por cobertura parcial de 2006.** El año 2006 solo reporta el segundo semestre (`PERIODO="2006B"`), con apenas 55 de 223 cultivos y ~26% del volumen de un año típico. Compararlo directamente contra años completos **subestimaría la producción agrícola de 2006** si no se documenta esta limitación explícitamente.

- **Sesgo de concentración en las anomalías detectadas.** Tanto el hallazgo de `Área Cosechada > Área Sembrada` (concentrado en Sucre, 2009-2010, cultivos de raíz) como el de `Área Sembrada=0` con producción positiva (concentrado en `HORTALIZA FRESCA`, ciclo transitorio) muestran que las inconsistencias **no están distribuidas uniformemente**: afectan más a ciertos cultivos, departamentos y años. Si estos registros se eliminaran sin análisis (en vez de marcarse con flags), el dataset resultante subrepresentaría esos grupos de forma no aleatoria, introduciendo sesgo de selección.

- **Fuentes de reporte no verificadas independientemente.** Tanto EVA como IDEAM son fuentes administrativas de autorreporte municipal/institucional; no hay forma de auditar sesgos de subreporte en el origen (por ejemplo, municipios con menor capacidad institucional podrían reportar de forma menos consistente), lo cual es una limitación estructural de los datos y no algo corregible en el pipeline.

---

## 3. Ajustes aplicados y decisiones de mejora (justificación metodológica)

**Ajustes ya aplicados en el pipeline:**
1. Los tres hallazgos de la sección 1 se marcaron con columnas `FLAG_AREA_SEMBRADA_CERO_PRODUCCION_POSITIVA`, `FLAG_AREA_COSECHADA_MAYOR_SEMBRADA` y `FLAG_RENDIMIENTO_INCONSISTENTE`, conservando el dato original. *Justificación:* eliminar o corregir sin evidencia introduciría un sesgo metodológico peor que el problema original — se preserva la información para que la decisión de tratamiento la tome quien tenga conocimiento de dominio agrícola.

**Decisiones de mejora propuestas para las siguientes fases:**

2. **Solicitar la ficha metodológica oficial de EVA** para aclarar la definición operativa de "Área Sembrada" antes de la Fase 4. *Justificación:* el hallazgo de 557 registros con producción sin área reportada podría explicarse por un concepto metodológico distinto al asumido (p. ej. área *nueva* vs. área *total en producción*); sin esa ficha, cualquier tratamiento sería especulativo.

3. **Definir explícitamente una estrategia de agregación estación→municipio antes de integrar EVA con IDEAM**, dado que la relación es 1:N (hasta 49 estaciones por municipio). *Justificación:* promediar sin ponderar introduciría sesgo hacia estaciones no representativas; se debe documentar el criterio (p. ej. ponderación por cercanía o por completitud histórica) antes del merge, no después.

4. **Tratar el año 2006 de forma diferenciada en cualquier análisis longitudinal** (excluirlo de comparaciones año a año o normalizarlo por cobertura), en vez de incluirlo o excluirlo silenciosamente. *Justificación:* ya se demostró que es un año real pero parcial (100% de sus municipios continúan reportando en 2007), por lo que excluirlo perdería información válida, pero compararlo sin ajuste distorsionaría cualquier serie de tiempo.

Estos hallazgos son insumo directo para la auditoría de sesgo del Entregable 2 y se relacionan con los principios de equidad de datos de O'Neil (2016): un modelo construido sobre datos con cobertura geográfica y temporal desigual —sin marcar ni corregir explícitamente esas brechas— puede reproducir y amplificar las desigualdades ya presentes en el proceso de recolección.
