# 08. Manual de Usuario — ENTRE TABLAS | by Wood & Sweet

## 1. Área pública (Clientes)

1. **Inicio (`/`):** Presentación de la marca **ENTRE TABLAS | by Wood & Sweet**, acceso directo al configurador, vista previa del calendario de reservas, categorías gastronómicas y explicación en 3 pasos.
2. **Nuestras propuestas (`/propuestas/`):** Catálogo filtrable por categoría, término de búsqueda y orden de precio/nombre. Cada ficha muestra fotografía real, raciones recomendadas, stock disponible y botón **Personalizar**.
3. **Personaliza tu tabla (`/personalizar/`):** Flujo guiado en 6 pasos:
   - **Paso 1:** Elección de propuesta principal.
   - **Paso 2:** Elección de tamaño (`S`, `M` o `L`), número de comensales y cantidad.
   - **Paso 3:** Ocasión especial y extras/complementos opcionales.
   - **Paso 4:** Fecha de reserva y franja horaria con verificación de cupo.
   - **Paso 5:** Datos de contacto, intolerancias/observaciones y envío.
   - **Paso 6:** Confirmación con código único `ET-...` y botón **Descargar resumen PDF**.
4. **Reserva tu fecha (`/reservar/`):** Calendario mensual interactivo con plazas libres por jornada y salto directo al configurador con la fecha preseleccionada.
5. **Mi pedido (`/pedido/consultar/`):** Consulta segura de una solicitud previa introduciendo código único y correo electrónico.
6. **Sobre Wood & Sweet (`/sobre-wood-and-sweet/`) y Contacto (`/contacto/`):** Historia de la identidad original, variantes del logotipo, vídeo real de presentación y formulario demostrativo.

## 2. Panel privado de gestión (`/gestion/`)

1. **Acceso (`/gestion/login/`):** Iniciar sesión con la cuenta staff configurada en `.env` (o en variables de entorno de Render).
2. **Resumen y analítica SQL (`/gestion/`):** KPIs de actividad, gráfico de reservas de los próximos 7 días, tabla de pedidos por estado, informe SQL JOIN por categoría y alertas de stock bajo.
3. **Pedidos (`/gestion/pedidos/`):** Buscador, filtros por estado, detalle del pedido, avance de estado (`Pendiente → Confirmado → En preparación → Preparado → Entregado`) o cancelación con restauración automática de stock.
4. **Productos, Categorías, Extras y Disponibilidad:** Formularios completos de alta, edición, filtrado y eliminación o desactivación segura.
