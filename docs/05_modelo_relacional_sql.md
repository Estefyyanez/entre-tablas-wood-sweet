# 05. Modelo Relacional, DDL SQLite y Consultas SQL (UF2405)

## 1. Diseño del modelo relacional y normalización (3FN)

La base de datos SQLite está normalizada en Tercera Forma Normal (3FN), separando entidades maestras (`app_categoria`, `app_producto`, `app_extra`, `app_disponibilidadfecha`) de los documentos transaccionales (`app_pedido`) y sus tablas asociativas de detalle (`app_lineapedido`, `app_pedidoextra`).

Los precios históricos de compra (`precio_unitario`, `subtotal`) se almacenan en `app_lineapedido` y `app_pedidoextra` en el momento de confirmar el encargo para que futuras actualizaciones de tarifa en el catálogo no alteren pedidos previos.

### Diagrama Entidad-Relación (E-R)
- Fuente editable Mermaid: [`docs/uml/er_modelo_relacional.mmd`](uml/er_modelo_relacional.mmd)
- Representación visual SVG: [`docs/uml/er_modelo_relacional.svg`](uml/er_modelo_relacional.svg)

## 2. Integridad referencial y restricciones DDL

- **Activación explícita de claves foráneas:** En `app/apps.py`, mediante la señal `connection_created`, se ejecuta `PRAGMA foreign_keys = ON;` en cada conexión SQLite.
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

1. **JOIN + COUNT + SUM + AVG por categoría (`obtener_resumen_por_categoria_sql`):**
   - **Tablas unidas:** `app_categoria` ⋈ `app_producto` ⋈ `app_lineapedido` ⋈ `app_pedido`.
   - **Parámetros:** `[Pedido.Estado.CANCELADO]` (y opcionalmente `fecha_desde`, `fecha_hasta` con marcadores `%s`, nunca concatenación de entrada de usuario).
   - **Salida en panel:** Muestra por cada categoría el número de pedidos distintos, unidades solicitadas, importe simulado y ticket medio.
2. **Agregación por estado (`obtener_metricas_por_estado_sql`):**
   - Agrupa `app_pedido` por `estado` con `COUNT(id)`, `SUM(importe_total)` y `ROUND(AVG(importe_total), 2)`.
3. **Agregación global (`obtener_totales_globales_sql`):**
   - Calcula pedidos activos, cancelados, facturación simulada, ticket medio y comensales totales.
4. **Filtros dinámicos de actividad (`obtener_actividad_por_fecha`):**
   - Filtra por estado distinto de `CANCELADO` y rango dinámico de 7 días para alimentar el gráfico del panel privado.
5. **Transacciones ACID (`app/services/order_service.py`):**
   - `crear_pedido()` y `cambiar_estado_pedido()` están decoradas con `@transaction.atomic` y utilizan `select_for_update()` para garantizar atomicidad y rollback automático ante cualquier error.
