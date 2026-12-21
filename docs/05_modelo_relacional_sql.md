# 05. Modelo Relacional, DDL SQLite y Consultas SQL (UF2405)

## 1. Diseño del modelo relacional y normalización (3FN)

La base de datos SQLite está normalizada en Tercera Forma Normal (3FN), separando entidades maestras (`app_categoria`, `app_producto`, `app_extra`, `app_disponibilidadfecha`) de los documentos transaccionales (`app_pedido`) y sus tablas asociativas de detalle (`app_lineapedido`, `app_pedidoextra`).

Los precios históricos de compra (`precio_unitario`, `subtotal`) se almacenan en `app_lineapedido` y `app_pedidoextra` en el momento de confirmar el encargo para que futuras actualizaciones de tarifa en el catálogo no alteren pedidos previos.

### Diagrama Entidad-Relación (E-R)
- Fuente editable Mermaid: [`docs/uml/er_modelo_relacional.mmd`](uml/er_modelo_relacional.mmd)
- Representación visual SVG: [`docs/uml/er_modelo_relacional.svg`](uml/er_modelo_relacional.svg)

## 2. Integridad referencial y restricciones DDL

- **Activación explícita de claves foráneas y modo concurrente:** En `app/apps.py`, mediante la señal `connection_created`, se ejecutan `PRAGMA foreign_keys = ON;`, `PRAGMA busy_timeout = 5000;` y `PRAGMA journal_mode = WAL;` (en bases en disco).
- **Claves primarias y foráneas:** Todas las relaciones utilizan `PRIMARY KEY AUTOINCREMENT` y `REFERENCES ...` con políticas `PROTECT` (en catálogo referenciado por pedidos) o `CASCADE` (líneas dependientes de un pedido).
- **Restricciones `UNIQUE`:** `Categoria.nombre`, `Categoria.slug`, `Producto.slug`, `Extra.nombre`, `DisponibilidadFecha.fecha` y `Pedido.codigo`.
- **Restricciones `CHECK` reales en SQLite:**
  - `chk_producto_precio_no_negativo`, `chk_producto_stock_no_negativo`, `chk_producto_raciones_positivas`
  - `chk_extra_precio_no_negativo`, `chk_extra_stock_no_negativo`
  - `chk_disponibilidad_capacidad_no_negativa`
  - `chk_pedido_comensales_validos` (`>= 1 AND <= 200`) y `CHECK >= 0` en importes
  - `chk_linea_cantidad_positiva` (`> 0`) y `chk_pedido_extra_cantidad_positiva` (`> 0`)

El script DDL completo exportado directamente desde `db.sqlite3` se encuentra en [`sql/schema.sql`](../sql/schema.sql).

## 3. Consultas SQL documentadas y ejecutadas en la aplicación

Las consultas están almacenadas en [`sql/consultas_evaluacion.sql`](../sql/consultas_evaluacion.sql) y ejecutadas de forma real y parametrizada en [`app/repositories/analytics_repository.py`](../app/repositories/analytics_repository.py):

1. **JOIN + COUNT + SUM + AVG por categoría sin duplicidades (`obtener_resumen_por_categoria_sql`):**
   - **Tablas unidas:** `app_categoria` ⋈ `app_producto` ⋈ `app_lineapedido` ⋈ `app_pedido`.
   - **Estrategia de agregación:** Emplea una CTE (`WITH categoria_pedido AS (...)`) que agrupa primero por `(c.id, c.nombre, p.id)` sumando `lp.cantidad` y `lp.subtotal` de las líneas pertenecientes a cada categoría. La consulta exterior calcula `COUNT(pedido_id)`, `SUM(unidades_pedido_cat)`, `SUM(importe_productos_pedido_cat)` y `ROUND(AVG(importe_productos_pedido_cat), 2)`.
   - **Por qué evita errores:** No atribuye el `importe_total` completo del pedido (que incluye ajustes globales y extras) a cada categoría ni duplica importes cuando un pedido tiene varias líneas en la misma categoría o combina categorías distintas; además, promedia importes por `(pedido, categoría)` y no por línea individual.
   - **Parámetros:** `[Pedido.Estado.CANCELADO]` y opcionalmente `fecha_desde`, `fecha_hasta` con marcadores `%s`.
2. **Agregación por estado (`obtener_metricas_por_estado_sql`):**
   - Agrupa `app_pedido` por `estado` con `COUNT(id)`, `SUM(importe_total)` y `ROUND(AVG(importe_total), 2)`.
3. **Agregación global (`obtener_totales_globales_sql`):**
   - Calcula solicitudes activas, canceladas, importe total de solicitudes activas, ticket medio y comensales previstos.
4. **Filtros dinámicos de actividad (`obtener_actividad_por_fecha`):**
   - Filtra por estado distinto de `CANCELADO` y rango dinámico de 7 días para alimentar el gráfico del panel privado.

## 4. Control transaccional ACID y concurrencia en SQLite (`app/services/order_service.py`)

SQLite no implementa bloqueo de filas mediante `SELECT ... FOR UPDATE` (`select_for_update()` en Django actúa como operación sin efecto sobre SQLite). Para garantizar atomicidad, consistencia y seguridad bajo concurrencia real se distinguen dos capas en `order_service.py`:

- **Funciones públicas con gestión de conflictos de escritura:** `crear_pedido(...)` y `cambiar_estado_pedido(...)` delegan en `_ejecutar_con_reintento_sqlite(...)`, que captura bloqueos transitorios de SQLite (`OperationalError: ... locked`) fuera de la transacción y reintenta hasta 5 veces con espera progresiva; si el bloqueo persiste, lanza `NegocioError` controlado.
- **Funciones internas atómicas (`@transaction.atomic`):**
  1. `_crear_pedido_atomico(...)`:
     - Valida la disponibilidad inicial mediante `validar_disponibilidad_reserva()`.
     - Descuenta stock de producto y extras mediante **actualizaciones condicionales atómicas con `F()`** (`Producto.objects.filter(pk=..., activo=True, stock_disponible__gte=cantidad).update(stock_disponible=F("stock_disponible") - cantidad)`), garantizando en una única instrucción SQL que `stock_disponible` nunca baje de cero. Si devuelve `0` filas afectadas, lanza `StockInsuficienteError` y ejecuta `ROLLBACK`.
     - Recalcula importes en Python (`calcular_presupuesto()`), inserta `Pedido` (`stock_descontado=True`) y **revalida el cupo diario bajo el bloqueo de escritura de SQLite**; si se supera `capacidad_maxima`, lanza `ReservaNoDisponibleError` y revierte todo (`ROLLBACK`).
     - Inserta `LineaPedido` y `PedidoExtra` y confirma (`COMMIT`); ante cualquier excepción intermedia se revierte toda la operación.
  2. `_cambiar_estado_pedido_atomico(...)`:
     - Aplica una **transición condicional atómica** (`Pedido.objects.filter(pk=..., estado=estado_anterior).update(estado=nuevo_estado, ...)`), evitando conflictos de escritura simultánea.
     - Al cancelar, realiza un **reclamo atómico de restauración única** (`Pedido.objects.filter(pk=..., stock_descontado=True).update(stock_descontado=False)`); solo si devuelve `1` fila actualizada restaura el inventario mediante `F("stock_disponible") + cantidad`.
