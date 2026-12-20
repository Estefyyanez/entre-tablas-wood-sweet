# 02. Modelo de Desarrollo, Scrum, Product Backlog y Kanban

## 1. Justificación del modelo iterativo (Scrum) frente a Cascada

Para **ENTRE TABLAS | by Wood & Sweet** se adopta un enfoque iterativo e incremental basado en **Scrum**:

- **Por qué Scrum:** Permite entregar valor verificable desde el primer sprint (modelo SQLite y catálogo), validar rápidamente la fórmula del configurador con reglas reales del negocio y adaptar la interfaz visual boutique sin esperar al final del proyecto.
- **Por qué se descarta el modelo en Cascada:** En un proyecto web orientado a experiencia de usuario y personalización de producto, congelar todos los detalles visuales y de interacción desde el día cero sin prototipos navegables incrementa el riesgo de desajuste entre el configurador, las reglas de negocio y el diseño final.

## 2. Definición del MVP (Producto Mínimo Viable)

El MVP cubre el núcleo obligatorio de la rúbrica:
- Base de datos SQLite normalizada con migraciones y `seed_demo` idempotente.
- Catálogo filtrable, configurador por pasos con cálculo en Python y reservas con cupo diario.
- Creación transaccional de pedido, descarga de PDF con ReportLab y panel privado CRUD con consultas SQL (`JOIN`, `COUNT`, `SUM`, `AVG`).

## 3. Plan de tres Sprints

| Sprint | Objetivo | Tareas clave | Entregable verificable |
| :--- | :--- | :--- | :--- |
| **Sprint 1: Núcleo de datos y dominio** | Consolidar el modelo SQLite y la lógica de negocio ACID. | Modelos + constraints `CHECK`, `PRAGMA foreign_keys`, `pricing_service`, `availability_service`, `order_service`, `seed_demo`, `schema.sql`. | Migraciones aplicadas, 14 productos y 6 pedidos demo cargados, pruebas de rollback y stock. |
| **Sprint 2: Experiencia pública y PDF** | Completar el flujo del cliente desde inicio hasta descarga PDF. | Templates HTML5 semánticos, CSS boutique, configurador de 6 pasos, APIs de previsualización, calendario mensual, ReportLab PDF. | Reserva completa end-to-end con código único y PDF descargable sin errores de maquetación. |
| **Sprint 3: Panel privado, calidad y entrega** | Asegurar gestión CRUD, analítica SQL, documentación y despliegue. | Panel `/gestion/` protegido, CRUD completo, gráficos y SQL JOIN, pruebas `pytest`, `flake8`, documentación UF2406, UML y paquete GitHub/Render. | Suite `pytest` en verde, `flake8` limpio, documentación completa y carpeta lista para GitHub. |

## 4. Product Backlog

| ID | Elemento | Prioridad | Estimación (pts) | Sprint |
| :--- | :--- | :--- | :---: | :---: |
| PB-01 | Modelado SQLite con PK/FK/CHECK y `seed_demo` | Alta | 8 | 1 |
| PB-02 | Motor de cálculo de presupuestos en Python | Alta | 5 | 1 |
| PB-03 | Control de disponibilidad y cupos diarios | Alta | 5 | 1 |
| PB-04 | Transacción ACID de creación y cancelación de pedido | Alta | 8 | 1 |
| PB-05 | Diseño visual boutique accesible e Inicio | Alta | 5 | 2 |
| PB-06 | Configurador guiado de 6 pasos + API JSON | Alta | 8 | 2 |
| PB-07 | Generación de comprobante PDF con ReportLab | Alta | 5 | 2 |
| PB-08 | Panel privado CRUD + analítica SQL JOIN/COUNT/SUM | Alta | 8 | 3 |
| PB-09 | Pruebas automatizadas `pytest` (19 casos) y logging | Alta | 5 | 3 |
| PB-10 | Documentación ERS, UML, RTM y preparación Render | Media | 5 | 3 |

## 5. Tablero Kanban del proyecto

> **Nota de transparencia:** Este tablero refleja el seguimiento interno en Markdown dentro del repositorio; no existe un tablero conectado en GitHub Projects hasta que se cree el repositorio remoto.

| Backlog | To Do | In Progress | Done |
| :--- | :--- | :--- | :--- |
| Publicación en repositorio GitHub público | Conectar servicio web en Render | Revisión final de evidencias en navegador | PB-01 Modelo SQLite + DDL + `seed_demo` |
| Capturas definitivas tras despliegue remoto | Revisar variables de entorno en Render | | PB-02 Servicio de precios Python |
| | | | PB-03 Disponibilidad y calendario |
| | | | PB-04 Transacciones ACID y rollback |
| | | | PB-05/06/07 Web pública, configurador y PDF |
| | | | PB-08/09 Panel privado CRUD, SQL y 19 tests |
