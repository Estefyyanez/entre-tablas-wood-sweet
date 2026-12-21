# 01. Especificación de Requisitos de Software (ERS)

**Proyecto:** ENTRE TABLAS | by Wood & Sweet  
**Alcance académico:** UF2405 (Modelo de programación web y bases de datos) y UF2406 (Pruebas, ciclo de vida, UML y documentación)  

## 1. Introducción y alcance

**ENTRE TABLAS** es una plataforma web demostrativa construida sobre Django 5 y SQLite para centralizar la personalización de tablas gourmet, consulta de disponibilidad por fecha, solicitud de reservas con presupuesto calculado en servidor y gestión integral de catálogo y pedidos para **Wood & Sweet**.

El sistema funciona como demostrador comercial sin pasarela de pagos electrónica ni confirmaciones comerciales automáticas reales.

## 2. Actores del sistema

| Actor | Descripción | Área de acceso |
| :--- | :--- | :--- |
| **Cliente / Visitante** | Persona que explora el catálogo, personaliza una tabla, consulta fechas disponibles, envía una solicitud y descarga su resumen PDF. | Área pública (`/`, `/propuestas/`, `/personalizar/`, `/reservar/`, `/pedido/...`) |
| **Administrador (Staff)** | Responsable del negocio que autentica su sesión para gestionar categorías, productos, extras, cupos de fechas, cambios de estado de pedidos y estadísticas SQL. | Área privada (`/gestion/...`) protegida con autenticación Django |

## 3. Requisitos funcionales (RF)

| Código | Nombre | Descripción |
| :--- | :--- | :--- |
| **RF-01** | Catálogo filtrable | Listar categorías y productos activos con búsqueda por texto, filtro por categoría y ordenación por precio o nombre. |
| **RF-02** | Configurador por pasos | Permitir configurar propuesta, tamaño (`S`, `M`, `L`), número de comensales, cantidad, extras, ocasión, fecha, franja y observaciones. |
| **RF-03** | Cálculo de presupuesto en servidor | Calcular en Python (`pricing_service.py`) el precio base, ajuste por tamaño/comensales, extras y total sin confiar en importes del cliente. |
| **RF-04** | Calendario y control de cupos | Consultar disponibilidad diaria, bloquear fechas pasadas o cerradas y respetar el límite de reservas por jornada. |
| **RF-05** | Creación transaccional de pedido | Registrar `Pedido`, `LineaPedido` y `PedidoExtra` dentro de `transaction.atomic()` descontando stock de forma consistente. |
| **RF-06** | Comprobante PDF descargable | Generar un PDF comercial maquetado con ReportLab (`pdf_service.py`) titulado *"Resumen de solicitud de pedido"* con el logotipo de Wood & Sweet, número de referencia, datos del cliente, fecha solicitada, productos y desglose económico, estado real del pedido, mensaje de agradecimiento y aclaración expresa de que *"Solicitud pendiente de confirmación. Este documento no acredita el pago ni constituye una factura."* |
| **RF-07** | Consulta privada de pedido propio | Permitir recuperar un pedido únicamente con `codigo` + `email_contacto` o sesión autorizada sin exponer pedidos ajenos. |
| **RF-08** | Autenticación del panel privado | Proteger todas las rutas `/gestion/...` mediante login Django y verificación `is_staff`. |
| **RF-09** | CRUD completo de catálogo | Alta, consulta, edición y eliminación/desactivación segura de categorías, productos, extras y reglas de disponibilidad. |
| **RF-10** | Gestión de estados y cancelación | Permitir transiciones `PENDIENTE -> CONFIRMADO -> EN_PREPARACION -> PREPARADO -> ENTREGADO` y cancelación con restauración única de stock. |
| **RF-11** | Analítica SQL con JOIN y agregaciones | Mostrar en el panel métricas obtenidas mediante consultas SQL parametrizadas (`JOIN`, `COUNT`, `SUM`, `AVG`). |
| **RF-12** | Páginas informativas y contacto | Ofrecer la portada comercial, la sección *Sobre Wood & Sweet* (con logotipo original, vídeo y galería curada) y la página de contacto con formulario validado en servidor bajo patrón PRG (sin envío automático de correo). |

## 4. Requisitos no funcionales (FURPS+)

- **Funcionalidad (F):** Validación estricta en servidor, protección CSRF, prevención de XSS y consultas SQL parametrizadas.
- **Usabilidad y Accesibilidad (U):** HTML5 semántico, diseño responsive móvil/tablet/escritorio, foco visible, etiquetas `label` vinculadas, `aria-live` y contraste orientado a WCAG 2.1 AA.
- **Fiabilidad (R):** Integridad referencial SQLite (`PRAGMA foreign_keys = ON`), restricciones `CHECK`, transacciones ACID con rollback ante fallos y logging en `logs/app.log`.
- **Rendimiento (P):** Consultas optimizadas con `select_related` / `prefetch_related` e índices en claves foráneas; estáticos comprimidos con WhiteNoise.
- **Soportabilidad (S):** Arquitectura por capas (`models`, `forms`, `views`, `services`, `repositories`), PEP 8 (`flake8`), tipado y suite `pytest`.
- **Restricciones (+):** Python 3.12, Django 5, SQLite como base relacional principal, sin React, sin Node.js, sin Firebase ni pagos reales.

## 5. Criterios globales de aceptación

1. Toda reserva fuera de fecha o sin cupo es rechazada antes de persistir datos.
2. Un fallo interno en la creación del pedido deja el stock intacto (rollback).
3. Cancelar un pedido restaura el stock una sola vez (`stock_descontado=False`).
4. Ningún visitante anónimo accede al panel `/gestion/` ni a pedidos de terceros.
5. Todas las pruebas automatizadas con `pytest -v` pasan sobre SQLite de pruebas.
