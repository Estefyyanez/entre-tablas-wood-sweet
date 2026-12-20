# 09. Guion de Defensa Oral (5–7 minutos) y Preguntas Clave

## 1. Guion estructurado (aprox. 6 minutos)

1. **Presentación del problema real (45 s):**
   - **ENTRE TABLAS | by Wood & Sweet** digitaliza un negocio artesanal real que normalmente gestiona encargos por mensajes sueltos.
   - Centraliza catálogo, presupuesto transparente, agenda con cupos, comprobante PDF y panel interno sobre Django 5 y SQLite.
2. **Arquitectura por capas y seguridad (60 s):**
   - Separación en `models`, `forms`, `views`, `services`, `repositories` y `exceptions`.
   - Protección CSRF, escape frente a XSS, consultas SQL parametrizadas, privacidad de pedidos por código+correo y panel privado con login `is_staff`.
3. **Modelo relacional SQLite e integridad (60 s):**
   - 7 tablas normalizadas en 3FN (`Categoria`, `Producto`, `Extra`, `DisponibilidadFecha`, `Pedido`, `LineaPedido`, `PedidoExtra`).
   - `PRAGMA foreign_keys = ON` activado al conectar, `UNIQUE`, `NOT NULL` y `CHECK` reales en `sql/schema.sql`.
4. **SQL JOIN, agregaciones y transacciones ACID (60 s):**
   - Consulta SQL parametrizada en `analytics_repository.py` uniendo 4 tablas con `COUNT(DISTINCT ...)`, `SUM(...)` y `ROUND(AVG(...), 2)`.
   - `@transaction.atomic` y `select_for_update()` en `order_service.py`: si algo falla hace rollback; si se cancela, restaura stock una sola vez mediante `stock_descontado`.
5. **Configurador inteligente y PDF (60 s):**
   - Flujo en 6 pasos; el JS consulta `/api/presupuesto/` para previsualizar, pero `pricing_service.py` recalcula siempre en Python al guardar el POST.
   - ReportLab genera el PDF con el logotipo original de Wood & Sweet y aviso claro de demostración.
6. **UF2406: Ciclo de vida, UML, pruebas y demo en vivo (60 s):**
   - ERS, Scrum, 8 historias INVEST, Gherkin, matriz RTM, 3 diagramas UML + E-R en SVG, logging en `logs/app.log` y **19 pruebas reales en `pytest -v`** pasando en ~2,7 s.
   - Demostración rápida en navegador: Inicio → Configurador → PDF → Panel `/gestion/`.

---

## 2. Cinco posibles preguntas difíciles de Pedro y respuestas técnicas

1. **¿Cómo garantizas que un cliente no manipule el precio desde las DevTools del navegador antes de enviar el pedido?**  
   *Respuesta:* El formulario HTML no envía ningún campo de precio total. Al hacer POST, `order_service.crear_pedido()` ignora cualquier cálculo del navegador, lee los precios oficiales desde SQLite (`Producto.precio_base` y `Extra.precio`) y ejecuta `pricing_service.calcular_presupuesto()` en Python en el servidor.

2. **¿Qué pasa si dos pasos dentro de la creación del pedido funcionan, pero el tercero falla (o se acaba el stock de un extra)?**  
   *Respuesta:* `crear_pedido()` está decorado con `@transaction.atomic` y bloquea filas con `select_for_update()`. Ante cualquier excepción (`StockInsuficienteError` o error interno), SQLite ejecuta un `ROLLBACK` completo y no queda ni el pedido ni líneas huérfanas ni stock descontado. Esto está demostrado en `test_rollback_atomico_ante_fallo_interno`.

3. **¿Cómo evitas que cancelar un pedido dos veces sume stock duplicado?**  
   *Respuesta:* El modelo `Pedido` incluye el campo booleano `stock_descontado` y `TRANSICIONES_PERMITIDAS` prohíbe pasar desde `CANCELADO` a otro estado. Al cancelar, `cambiar_estado_pedido()` solo devuelve unidades si `pedido.stock_descontado` es `True` y acto seguido lo pone a `False` dentro de la misma transacción.

4. **¿Por qué usas SQL explícito además del ORM de Django y cómo evitas SQL Injection?**  
   *Respuesta:* Para cumplir y demostrar claramente consultas relacionales `JOIN`, `COUNT`, `SUM` y `AVG` en `analytics_repository.py`. Las entradas dinámicas (como el estado o rango de fechas) se pasan siempre como lista de parámetros `cursor.execute(sql, params)` con marcadores `%s`, nunca mediante concatenación de cadenas.

5. **Si borras un producto desde el panel privado que ya aparece en pedidos anteriores, ¿se rompen los pedidos históricos?**  
   *Respuesta:* No. La clave foránea `LineaPedido.producto` usa `on_delete=models.PROTECT`. La vista de eliminación captura `ProtectedError` y, en lugar de borrar el registro, desactiva el producto (`activo = False`) manteniendo intactos los pedidos históricos y la integridad referencial.
