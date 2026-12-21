# 04. Matriz de Trazabilidad de Requisitos (RTM)

Todas las rutas y casos de prueba referenciados en esta matriz existen en el repositorio y han sido ejecutados tras la última modificación del código.

| Requisito | Historia | Componente de código real | Caso de prueba (`pytest`) | Evidencia |
| :--- | :--- | :--- | :--- | :--- |
| **RF-01** Catálogo filtrable | HU-01 | `app/repositories/catalog_repository.py::buscar_productos`, `app/views.py::catalogo_view` | `tests/test_models_sql.py::test_busqueda_con_filtros_dinamicos_y_ordenacion` | Pasa en `pytest -v` |
| **RF-02** Configurador por pasos | HU-02 | `app/forms.py::PersonalizadorPedidoForm`, `app/static/app/js/app.js`, `app/templates/app/public/personalizar.html` | `tests/test_views_security_pdf.py::test_flujo_completo_configurador_prg_y_pdf` | Pasa en `pytest -v` |
| **RF-03** Cálculo en servidor | HU-02 | `app/services/pricing_service.py::calcular_presupuesto`, `app/views.py::api_presupuesto_view` | `tests/test_services_transactions.py::test_calculo_precio_en_servidor`, `test_rechazo_cantidades_negativas_o_invalidas` | Pasa en `pytest -v` |
| **RF-04** Calendario y cupos | HU-03 | `app/services/availability_service.py`, `app/views.py::reservar_view` | `tests/test_services_transactions.py::test_rechazo_fechas_invalidas_y_sin_disponibilidad`, `test_apis_presupuesto_y_disponibilidad` | Pasa en `pytest -v` |
| **RF-05** Transacciones ACID | HU-04 | `app/services/order_service.py::crear_pedido` (`@transaction.atomic`, `F()`) | `tests/test_services_transactions.py::test_rollback_atomico_ante_fallo_interno`, `test_stock_insuficiente_producto_y_extra`, `test_concurrencia_stock_y_cupo_no_superan_limites` | Pasa en `pytest -v` |
| **RF-06** Comprobante PDF | HU-05 | `app/services/pdf_service.py::generar_pdf_pedido`, `app/views.py::pedido_pdf_view` | `tests/test_views_security_pdf.py::test_flujo_completo_configurador_prg_y_pdf` | PDF `%PDF-1.4` verificado |
| **RF-07** Privacidad de pedidos | HU-06 | `app/views.py::consultar_pedido_view`, `_puede_ver_pedido` | `tests/test_views_security_pdf.py::test_privacidad_pedidos_ajenos_y_consulta_por_codigo_email` | Pasa en `pytest -v` |
| **RF-08** Seguridad y CSRF | HU-07 | `app/views.py::staff_required`, `gestion_login_view`, `config/settings.py` | `tests/test_views_security_pdf.py::test_proteccion_panel_gestion_y_csrf` | Pasa en `pytest -v` |
| **RF-09** CRUD completo | HU-07 | `app/views.py::gestion_producto_*`, `gestion_categoria_*`, `gestion_extra_*`, `gestion_disponibilidad_*` | `tests/test_views_security_pdf.py::test_crud_completo_productos_y_desactivacion_segura`, `test_crud_categoria_y_logging_archivo` | Pasa en `pytest -v` |
| **RF-10** Estados y stock | HU-08 | `app/services/order_service.py::cambiar_estado_pedido` | `tests/test_services_transactions.py::test_confirmacion_transiciones_y_cancelacion_restaura_stock`, `test_concurrencia_cancelacion_restaura_stock_una_sola_vez`, `test_gestion_extras_disponibilidad_y_cambio_estado_web` | Pasa en `pytest -v` |
| **RF-11** Analítica SQL | HU-08 | `app/repositories/analytics_repository.py`, `sql/consultas_evaluacion.sql` | `tests/test_models_sql.py::test_sql_join_y_agregaciones`, `test_sql_resumen_categoria_multilinea_sin_duplicidades` | Pasa en `pytest -v` |
| **RNF-Integridad** SQLite | HU-04 | `app/models.py`, `app/apps.py::_activar_foreign_keys_sqlite`, `sql/schema.sql` | `tests/test_models_sql.py::test_sqlite_foreign_keys_activas`, `test_check_constraints_rechaza_precio_negativo` | Pasa en `pytest -v` |
| **RNF-Seed/Logs** | HU-08 | `app/management/commands/seed_demo.py`, `config/settings.py` (`LOGGING`) | `tests/test_models_sql.py::test_comando_seed_demo_es_idempotente`, `tests/test_views_security_pdf.py::test_crud_categoria_y_logging_archivo` | `logs/app.log` verificado |
