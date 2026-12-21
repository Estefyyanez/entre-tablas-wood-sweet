-- Consultas SQL parametrizadas de evaluacion (UF2405)
-- ENTRE TABLAS | by Wood & Sweet

-- 1. CONSULTA JOIN ENTRE TABLAS RELACIONADAS + AGREGACIONES (COUNT, SUM, AVG)
-- Utilizada en app/repositories/analytics_repository.py -> obtener_resumen_por_categoria_sql
-- Agrupa previamente por (categoria, pedido) para evitar duplicidades en pedidos multilinea
WITH categoria_pedido AS (
    SELECT
        c.id AS categoria_id,
        c.nombre AS categoria_nombre,
        p.id AS pedido_id,
        SUM(lp.cantidad) AS unidades_pedido_cat,
        SUM(lp.subtotal) AS importe_productos_pedido_cat
    FROM app_categoria c
    INNER JOIN app_producto pr ON pr.categoria_id = c.id
    INNER JOIN app_lineapedido lp ON lp.producto_id = pr.id
    INNER JOIN app_pedido p ON p.id = lp.pedido_id
    WHERE p.estado != 'CANCELADO'
    GROUP BY c.id, c.nombre, p.id
)
SELECT
    categoria_id,
    categoria_nombre,
    COUNT(pedido_id) AS total_pedidos,
    COALESCE(SUM(unidades_pedido_cat), 0) AS unidades_solicitadas,
    COALESCE(SUM(importe_productos_pedido_cat), 0.00) AS importe_productos,
    COALESCE(ROUND(AVG(importe_productos_pedido_cat), 2), 0.00) AS ticket_medio_productos
FROM categoria_pedido
GROUP BY categoria_id, categoria_nombre
ORDER BY importe_productos DESC, categoria_nombre ASC;

-- 2. CONSULTA DE AGREGACION POR ESTADO CON COUNT Y SUM
-- Utilizada en app/repositories/analytics_repository.py -> obtener_metricas_por_estado_sql
SELECT
    estado,
    COUNT(id) AS cantidad,
    COALESCE(SUM(importe_total), 0.00) AS importe_acumulado,
    COALESCE(ROUND(AVG(importe_total), 2), 0.00) AS importe_medio
FROM app_pedido
GROUP BY estado
ORDER BY cantidad DESC, estado ASC;

-- 3. CONSULTA DE AGREGACION GLOBAL DE ACTIVIDAD
-- Utilizada en app/repositories/analytics_repository.py -> obtener_totales_globales_sql
SELECT
    COUNT(id) AS total_pedidos,
    COUNT(CASE WHEN estado != 'CANCELADO' THEN 1 END) AS pedidos_activos,
    COUNT(CASE WHEN estado = 'CANCELADO' THEN 1 END) AS pedidos_cancelados,
    COALESCE(SUM(CASE WHEN estado != 'CANCELADO' THEN importe_total ELSE 0 END), 0.00) AS facturacion_simulada,
    COALESCE(ROUND(AVG(CASE WHEN estado != 'CANCELADO' THEN importe_total END), 2), 0.00) AS ticket_medio,
    COALESCE(SUM(CASE WHEN estado != 'CANCELADO' THEN numero_comensales ELSE 0 END), 0) AS comensales_totales
FROM app_pedido;

-- 4. CONSULTA CON FILTROS DINAMICOS (ejemplo parametrizado por fecha y estado)
-- Utilizada en app/repositories/analytics_repository.py -> obtener_actividad_por_fecha
SELECT
    fecha_reserva,
    COUNT(id) AS num_pedidos,
    COALESCE(SUM(importe_total), 0.00) AS total_dia
FROM app_pedido
WHERE estado != 'CANCELADO'
  AND fecha_reserva >= date('now')
  AND fecha_reserva <= date('now', '+6 days')
GROUP BY fecha_reserva
ORDER BY fecha_reserva ASC;

-- 5. VERIFICACION DE INTEGRIDAD REFERENCIAL Y CONSTRAINTS EN SQLITE
PRAGMA foreign_keys;
PRAGMA table_info('app_pedido');
PRAGMA index_list('app_pedido');
