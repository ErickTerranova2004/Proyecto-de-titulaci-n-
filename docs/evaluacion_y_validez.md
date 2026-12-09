# Evaluación experimental, amenazas a la validez y conclusiones

Versión vigente: **dataset v2 y modelo v2** (Random Forest como principal y XGBoost como alternativo). Las versiones v1 y v1.1 están retiradas (`est_registro = 'I'`): sus archivos, predicciones e informes se conservan para la trazabilidad (`informes/fase5_modelos_v1.md`, `informes/fase5_modelos_v1_1.md`, `informes/informe_calidad_dataset_v1_1.md`).

Detalle completo de esta evaluación: `informes/fase5_modelos_v2.md`. Script: `entrenar_modelos_v2.py`. Metadatos del modelo: `modelos/modelo_riesgo_v2.json` y `modelos/modelo_riesgo_v2_xgb.json`.

## 1. Datos

- **Variable objetivo:** y = 1 si un intento de despliegue a producción en GitHub Actions no se completa; y = 0 si se completa (`informes/fase2_variable_objetivo.md`, reglas 7 a 9).
- **Por qué esta etiqueta:** los repositorios públicos no registran incidentes en producción y GitHub guarda los estados de despliegue solo 90 días. Por eso se construyó un conjunto propio con la API de GitHub, con etiquetas observadas en la API de jobs y el YAML del workflow de cada commit.
- **Calidad de las etiquetas:** revisión manual de una muestra aleatoria (semilla 2027) contra los registros de cada paso: **47 de 49 correctas** (IC 95 % Wilson: 86,3 %–98,9 %).
- **Conjunto:** `datos_procesados/dataset_riesgo_despliegue_v2.csv` (SHA-256 `34a38c06a07c…`, congelado). **4.117 despliegues de 195 repositorios reales** (octubre de 2025 a noviembre de 2026), 401 no completados (**9,7 %**). Fecha de corte: 2026-11-09T16:09:30Z.
- **Excluidos:** GitHub Pages, hosting estático, entornos de prueba (staging) y vistas previas de pull requests.
- **Variables:** 33 (32 numéricas y `event`), todas conocidas **antes** de iniciar el despliegue. Se calculan con la misma función en el entrenamiento y en la plataforma (`backend/riesgo/services/features.py`); lo comprueba `backend/riesgo/tests/test_variables_v2.py`.

## 2. Diseño experimental

Fijado antes de ver los resultados:

- **Validación:** GroupKFold de 5 pliegues **por repositorio**: ningún repositorio está a la vez en entrenamiento y evaluación. Es anidada: modelo, calibración y umbral se ajustan solo con los pliegues de entrenamiento (GroupKFold interno de 5).
- **Desbalance:** pesos de clase balanceados (`class_weight="balanced"` en Random Forest; `scale_pos_weight` en XGBoost) y calibración sigmoide para devolver la probabilidad a la escala real.
- **Métricas:** PR-AUC (principal, adecuada con clases desbalanceadas), recall de y = 1, F1 y Brier (calibración); además precisión y ROC-AUC. IC 95 % por bootstrap de repositorios (1.000 réplicas).
- **Regla de selección:** XGBoost se elige solo si su PR-AUC supera al de Random Forest y el IC 95 % de la diferencia no incluye 0. Si no, Random Forest.
- **Líneas base:** predecir siempre y = 0 (su PR-AUC es la prevalencia) y la regla simple «riesgo alto si la ejecución anterior del workflow falló» (añadida después, solo como referencia).

## 3. Resultados de la validación por repositorio

| Modelo | PR-AUC (IC 95 %) | Recall y=1 | F1 | Brier | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Base: siempre y = 0 | 0,086 (0,069–0,108) | 0,000 | 0,000 | 0,088 | 0,439 |
| Regla: falló la ejecución anterior | 0,289 (0,206–0,388) | 0,521 | 0,496 | 0,071 | 0,717 |
| **Random Forest (principal)** | **0,415** (0,308–0,518) | **0,536** | **0,526** | **0,067** | **0,803** |
| XGBoost (alternativo) | 0,348 (0,248–0,446) | 0,459 | 0,428 | 0,074 | 0,758 |

- La tasa base del entrenamiento es 0,097 (media entre pliegues de la línea base); en el conjunto de las predicciones fuera de pliegue su PR-AUC es 0,086.
- **Selección:** XGBoost − Random Forest = −0,068 en PR-AUC (IC 95 %: −0,097 a −0,031). Se elige **Random Forest**.
- **Frente a la regla simple:** Random Forest − regla = +0,126 en PR-AUC (IC 95 %: +0,072 a +0,173). El modelo aporta más que mirar solo si la ejecución anterior falló.

## 4. Niveles de riesgo y recomendación

- **Límites** (riesgo relativo a la tasa base 0,097, regla fijada antes de entrenar): **bajo** < 9,7 %; **medio** de 9,7 % a 19,5 %; **alto** ≥ 19,5 %.
- **Recomendación automática:** alto → «Solicitar revisión previa»; bajo o medio → «Permitir el despliegue». El líder técnico la acepta o la cambia (autorizar, posponer o solicitar revisión).
- Tasa de no completados por nivel en la validación (fuera de pliegue): bajo 4,3 % (3.251), medio 9,5 % (378), alto 46,1 % (488).

## 5. Validación con despliegues reales posteriores

Datos al 23-11-2026: **1.423 despliegues** evaluables posteriores a la fecha de corte, de repositorios reales (sin demostración ni prueba), **193 no completados (13,6 %)**. Mismas ejecuciones y variables para los dos modelos; XGBoost se evalúa en sombra.

| Modelo | Nivel bajo | Nivel medio | Nivel alto | Brier [IC 95 %] | PR-AUC [IC 95 %] |
|---|---|---|---|---|---|
| **Random Forest** | **5,3 %** (64/1.197) | **30,3 %** (20/66) | **68,1 %** (109/160) | **0,082** [0,071–0,093] | **0,631** [0,556–0,698] |
| XGBoost | 6,0 % (68/1.138) | 23,1 % (33/143) | 64,8 % (92/142) | 0,089 [0,078–0,101] | 0,570 [0,489–0,640] |

- Diferencia XGBoost − Random Forest: Brier +0,0065 [+0,0040 – +0,0091]; PR-AUC −0,061 [−0,092 – −0,032]. **Random Forest es mejor de forma significativa** y se confirma la selección.
- El PR-AUC real (0,631) es mayor que el de la validación (0,415) en parte porque la prevalencia es mayor (13,6 % frente a 9,7 %): no se deben comparar directamente. Lo comparable es la separación entre niveles: en el alto falla el 68,1 % y en el bajo el 5,3 %.
- El nivel medio falló en el 30,3 % de los casos (66 despliegues, IC amplio): por eso se recomienda revisar si ese nivel también debería pedir revisión previa.

## 6. Explicabilidad

- SHAP (TreeExplainer) explica cada predicción con sus factores, en puntos de probabilidad. Son **asociaciones aprendidas, no causas**.
- Factor más influyente: **si la última ejecución del workflow falló** (`wf_ultimo_fallo`). Después: tasa de fallos previa del workflow y del repositorio.
- Efecto «sigue roto»: tras un fallo, la tasa de no completados es 47,3 %; si no, 5,2 %. El 52 % de los fallos viene justo después de otro fallo.
- La IA (Claude) **solo redacta** el resumen y las recomendaciones a partir de la probabilidad, el nivel y los factores SHAP; no cambia ninguno. Si falla, se usan las recomendaciones por reglas.

## 7. Historia de versiones: por qué v1 y v1.1 se retiraron

- **v1:** algunas reglas de etiquetado dependían del propio resultado de la ejecución y solo podían mover filas hacia y = 1. La tasa de fallos estaba inflada unos 4 puntos (19,6 % frente a 15,8 %). Se corrigió en v1.1.
- **v1.1:** su PR-AUC (0,677) era optimista: usaba GHALogs con partición temporal (el mismo repositorio en entrenamiento y prueba), la calibración veía los mismos repositorios que se evaluaban y usaba una variable posterior al despliegue (`reejecutado_por_otro`).
- **v2** corrige las tres cosas: conjunto propio con etiquetas observadas, validación anidada por repositorio y solo variables anteriores al despliegue. Sus cifras son más bajas, pero estiman mejor el rendimiento con repositorios nuevos, y los despliegues reales lo confirmaron (v2 superó a v1 de forma significativa en las mismas 1.423 ejecuciones; `informes/comparacion_sombra_v1.md`).

## 8. Amenazas a la validez

**Validez de constructo**
- La etiqueta mide si el intento de despliegue a producción terminó, no incidentes posteriores en producción.
- La detección de pasos de despliegue depende de patrones conocidos; hay un caso documentado de error del patrón (`\bplan\b`), pendiente porque cambiaría el dataset congelado.

**Validez interna**
- El modelo detecta bien lo que «sigue roto», pero le cuesta anticipar cambios nuevos en workflows sanos: cuando la ejecución anterior no falló (3.675 filas, 5,2 % de fallos), detecta 19 de 192 fallos con su umbral (PR-AUC 0,155, unas 3 veces la prevalencia).
- La regla simple de comparación se añadió después de ver los resultados; no interviene en la selección.

**Validez externa**
- Repositorios públicos de terceros, no de una empresa concreta.
- Con un token de solo lectura no se obtienen vulnerabilidades, cobertura ni datos de Jira o SonarQube de repositorios de terceros.

**Validez de conclusión**
- 401 positivos en el entrenamiento: los IC de PR-AUC tienen una amplitud de unos ±0,1.
- El nivel medio en despliegues reales tiene solo 66 casos.

## 9. Conclusiones vinculadas a los objetivos

1. **OE1 – Integración con GitHub.** La plataforma sincroniza ejecuciones y commits sin duplicados, controla el límite de uso de la API y analiza los despliegues nuevos cada 4 horas. El token solo vive en el servidor.
2. **OE2 – Modelo predictivo.** Con 4.117 despliegues de 195 repositorios, Random Forest obtuvo PR-AUC 0,415 con repositorios no vistos (base 0,097) y 0,631 con 1.423 despliegues reales posteriores. Supera a XGBoost y a la regla simple. **Predice si un intento de despliegue se completará, no incidentes en producción.**
3. **OE3 – Explicación y panel.** Cada análisis muestra probabilidad, nivel, recomendación y factores SHAP, con panel e historial por rol. Pruebas: 355 del backend, 104 del frontend y 53 de 54 casos de prueba; 0,33 s por análisis (RNF06: ≤ 30 s).

## 10. Trabajo futuro

- Integrar **SonarQube** (calidad, vulnerabilidades y cobertura del código nuevo) y **Jira** (tipo de cambio, prioridad, hotfix) con acceso a una organización, para anticipar cambios riesgosos en workflows sanos.
- Revisar la recomendación del nivel medio con más despliegues reales.
- Publicar la plataforma con HTTPS y probarla con un equipo real durante varias semanas.
- Seguir acumulando despliegues reales verificados y reentrenar con ellos.
