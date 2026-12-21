# 03. Historias de Usuario (INVEST) y Escenarios Gherkin

## Parte A — Historias de Usuario INVEST

### HU-01 · Explorar y filtrar catálogo gastronómico
- **Como** cliente interesado en tablas gourmet,  
- **Quiero** filtrar las propuestas por categoría, palabra clave y precio,  
- **Para** encontrar rápidamente la opción adecuada a mi evento.  
- **Prioridad:** Alta · **Estimación:** 3 puntos  
- **Criterios de aceptación:** Muestra únicamente propuestas activas, permite limpiar filtros, mantiene imágenes proporcionadas con texto alternativo.  
- **Relación:** RF-01 · `tests/test_models_sql.py::test_busqueda_con_filtros_dinamicos_y_ordenacion`

### HU-02 · Personalizar tabla y obtener presupuesto transparente
- **Como** cliente,  
- **Quiero** seleccionar tipo de tabla, tamaño (`S/M/L`), comensales y extras paso a paso,  
- **Para** conocer el desglose exacto calculado por el sistema antes de confirmar.  
- **Prioridad:** Alta · **Estimación:** 8 puntos  
- **Criterios de aceptación:** El paso a paso conserva selecciones al retroceder; el servidor recalcula el total desde la base de datos en `pricing_service.py`.  
- **Relación:** RF-02, RF-03 · `tests/test_services_transactions.py::test_calculo_precio_en_servidor`

### HU-03 · Consultar disponibilidad real de fechas
- **Como** cliente,  
- **Quiero** ver en un calendario qué fechas tienen plazas disponibles y cuáles están cerradas,  
- **Para** elegir una jornada válida sin esperar confirmación manual por mensajes.  
- **Prioridad:** Alta · **Estimación:** 5 puntos  
- **Criterios de aceptación:** Rechaza fechas anteriores al mínimo de antelación, fechas bloqueadas y fechas con cupo lleno.  
- **Relación:** RF-04 · `tests/test_services_transactions.py::test_rechazo_fechas_invalidas_y_sin_disponibilidad`

### HU-04 · Confirmar solicitud con integridad transaccional
- **Como** responsable del negocio,  
- **Quiero** que cada solicitud verifique y descuente el stock dentro de una transacción atómica,  
- **Para** evitar vender productos agotados o dejar pedidos a medias ante un fallo.  
- **Prioridad:** Alta · **Estimación:** 8 puntos  
- **Criterios de aceptación:** Si falla la validación o la BD, se hace rollback completo y el stock no cambia.  
- **Relación:** RF-05 · `tests/test_services_transactions.py::test_rollback_atomico_ante_fallo_interno`

### HU-05 · Descargar comprobante PDF de solicitud de pedido
- **Como** cliente,  
- **Quiero** descargar un PDF con el resumen de mi solicitud de pedido, referencia, fecha, estado y desglose,  
- **Para** conservar un comprobante claro y presentable mientras el equipo confirma mi encargo.  
- **Prioridad:** Alta · **Estimación:** 5 puntos  
- **Criterios de aceptación:** El archivo descargado tiene cabecera `%PDF-`, incluye el logotipo de Wood & Sweet, el título *"Resumen de solicitud de pedido"*, número de referencia, datos del cliente, fecha solicitada, productos y desglose del importe, estado real del pedido, mensaje de agradecimiento y la aclaración expresa de que *"Solicitud pendiente de confirmación. Este documento no acredita el pago ni constituye una factura."*  
- **Relación:** RF-06 · `tests/test_views_security_pdf.py::test_flujo_completo_configurador_prg_y_pdf`

### HU-06 · Proteger la privacidad de pedidos frente a terceros
- **Como** cliente,  
- **Quiero** que mi pedido y su PDF no puedan ser vistos por otros usuarios mediante la URL,  
- **Para** proteger mis datos de contacto y detalles del encargo.  
- **Prioridad:** Alta · **Estimación:** 3 puntos  
- **Criterios de aceptación:** Solo la sesión creadora, un usuario que valide código + correo, o el personal staff autenticado accede al detalle y PDF.  
- **Relación:** RF-07 · `tests/test_views_security_pdf.py::test_privacidad_pedidos_ajenos_y_consulta_por_codigo_email`

### HU-07 · Gestionar catálogo e inventario en panel privado
- **Como** administrador de Wood & Sweet,  
- **Quiero** crear, editar, filtrar y eliminar/desactivar productos, categorías y extras desde un área autenticada,  
- **Para** mantener la oferta actualizada sin tocar código ni base de datos manual.  
- **Prioridad:** Alta · **Estimación:** 5 puntos  
- **Criterios de aceptación:** Acceso restringido a staff; si un producto tiene pedidos históricos, se desactiva preservando integridad referencial.  
- **Relación:** RF-08, RF-09 · `tests/test_views_security_pdf.py::test_crud_completo_productos_y_desactivacion_segura`

### HU-08 · Controlar estados de pedido y analítica SQL
- **Como** administrador,  
- **Quiero** avanzar los pedidos por sus estados, cancelar restaurando stock una sola vez y consultar métricas SQL por categoría,  
- **Para** organizar la producción semanal y analizar la demanda.  
- **Prioridad:** Alta · **Estimación:** 5 puntos  
- **Criterios de aceptación:** Transiciones inválidas bloqueadas; cancelación restaura stock una única vez; dashboard ejecuta consulta JOIN + COUNT + SUM + AVG.  
- **Relación:** RF-10, RF-11 · `tests/test_services_transactions.py::test_confirmacion_transiciones_y_cancelacion_restaura_stock`

---

## Parte B — Escenarios Gherkin (Given / When / Then)

```gherkin
Característica: Personalización, reserva, transacciones y gestión en ENTRE TABLAS

  Escenario 1: Personalización y cálculo de precio en servidor
    Dado un producto activo "Tabla Ibérica Test" con precio base 40.00 EUR
    Cuando el cliente selecciona tamaño "M", 7 comensales, 1 tabla y 2 unidades de "Miel y romero" (3.50 EUR)
    Entonces el servicio Python calcula importe base 40.00 EUR, ajuste 23.00 EUR, extras 7.00 EUR y total 70.00 EUR

  Escenario 2: Reserva en fecha disponible y descarga PDF
    Dado que existen plazas libres para dentro de 3 días y stock suficiente
    Cuando el cliente envía el formulario de personalización con datos válidos
    Entonces se crea el pedido con código único "ET-...", se descuenta el stock y puede descargar el comprobante PDF

  Escenario 3: Reserva en fecha bloqueada o sin cupo
    Dado que una fecha está marcada como bloqueada o ha alcanzado su capacidad máxima diaria
    Cuando el cliente intenta confirmar una reserva para esa fecha
    Entonces el sistema lanza ReservaNoDisponibleError y no crea ningún pedido ni altera el stock

  Escenario 4: Stock insuficiente en producto o extra
    Dado que un producto tiene 5 unidades en stock
    Cuando un cliente solicita 8 unidades en el configurador
    Entonces el sistema lanza StockInsuficienteError y mantiene el stock en 5 unidades

  Escenario 5: Rollback ante fallo interno en transacción
    Dado un producto con stock inicial de 10 unidades
    Cuando se produce una excepción durante la transacción de creación del pedido
    Entonces SQLite ejecuta rollback completo y el stock sigue siendo 10 unidades

  Escenario 6: Cancelación de pedido y restauración única de stock
    Dado un pedido confirmado que descontó 2 unidades de producto
    Cuando el administrador cambia el estado del pedido a "CANCELADO"
    Entonces el stock del producto aumenta en 2 unidades y "stock_descontado" pasa a False para impedir restauraciones duplicadas

  Escenario 7: Protección de vistas administrativas frente a usuarios no autorizados
    Dado un visitante anónimo o un usuario sin permisos de staff
    Cuando intenta acceder a "/gestion/"
    Entonces el sistema deniega el acceso y redirige al inicio de sesión o a la página principal
```
