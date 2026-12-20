# 07. Estrategia y Evidencias de Pruebas (UF2406)

## 1. Configuración

- **Framework:** `pytest` + `pytest-django` configurado en [`pytest.ini`](../pytest.ini).
- **Base de datos de pruebas:** SQLite en memoria / temporal gestionada automáticamente por `pytest-django`, sin alterar `db.sqlite3`.
- **Calidad de código:** `flake8` configurado en [`.flake8`](../.flake8) (0 advertencias).

## 2. Cobertura real de pruebas automatizadas (21 casos)

### `tests/test_models_sql.py` (5 pruebas)
1. `test_sqlite_foreign_keys_activas`: Comprueba `PRAGMA foreign_keys == 1`.
2. `test_check_constraints_rechaza_precio_negativo`: Verifica `IntegrityError` ante precios negativos.
3. `test_sql_join_y_agregaciones`: Ejecuta y valida `JOIN` + `COUNT` + `SUM` + `AVG`.
4. `test_busqueda_con_filtros_dinamicos_y_ordenacion`: Valida filtros, ordenación y resistencia frente a payload SQLi.
5. `test_comando_seed_demo_es_idempotente`: Verifica idempotencia de `python manage.py seed_demo`.

### `tests/test_services_transactions.py` (6 pruebas)
6. `test_calculo_precio_en_servidor`: Verifica base + factor tamaño + comensales extra + extras.
7. `test_rechazo_cantidades_negativas_o_invalidas`: Rechaza cantidades negativas, cero o tamaños inválidos.
8. `test_rechazo_fechas_invalidas_y_sin_disponibilidad`: Rechaza fechas pasadas, bloqueadas y cupos completos.
9. `test_stock_insuficiente_producto_y_extra`: Lanza `StockInsuficienteError` preservando stock.
10. `test_rollback_atomico_ante_fallo_interno`: Simula fallo dentro de `transaction.atomic()` y comprueba rollback íntegro.
11. `test_confirmacion_transiciones_y_cancelacion_restaura_stock`: Valida flujo de estados, bloqueo de saltos inválidos y restauración única de stock al cancelar.
12. `test_concurrencia_stock_y_cupo_no_superan_limites`: Ejecuta hilos simultáneos contra SQLite verificando que `F()` y la revalidación transaccional impiden stock negativo o sobrecupo.
13. `test_concurrencia_cancelacion_restaura_stock_una_sola_vez`: Ejecuta cancelaciones concurrentes verificando que el stock solo se restaura una vez.

### `tests/test_views_security_pdf.py` (8 pruebas)
14. `test_vistas_publicas_y_404_controlado`: Todas las rutas públicas devuelven 200 y ruta inexistente devuelve 404.
15. `test_flujo_completo_configurador_prg_y_pdf`: Simula POST en configurador, redirect PRG, escape XSS y descarga `%PDF-`.
16. `test_privacidad_pedidos_ajenos_y_consulta_por_codigo_email`: Impide acceso público a pedidos de terceros.
17. `test_proteccion_panel_gestion_y_csrf`: Verifica redirección a login para anónimos, bloqueo a no-staff y rechazo 403 sin token CSRF.
18. `test_crud_completo_productos_y_desactivacion_segura`: Alta, listado filtrado, edición, borrado físico y desactivación si tiene pedidos.
19. `test_crud_categoria_y_logging_archivo`: CRUD de categorías, renderizado de dashboard y verificación de `logs/app.log` sin PII sensible.
20. `test_apis_presupuesto_y_disponibilidad`: Comprueba respuestas JSON de `/api/presupuesto/` y `/api/disponibilidad/`.
21. `test_gestion_extras_disponibilidad_y_cambio_estado_web`: CRUD de extras, reglas de fechas y cambio de estado desde `/gestion/`.

## 3. Ejecución observada

```text
.\.venv\Scripts\pytest.exe -v
21 passed in 2.95s

.\.venv\Scripts\flake8.exe app config tests
(exit code 0, sin advertencias)

.\.venv\Scripts\python.exe manage.py check
System check identified no issues (0 silenced).
```
