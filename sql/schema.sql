-- Esquema DDL real exportado desde SQLite para ENTRE TABLAS | by Wood & Sweet
PRAGMA foreign_keys = ON;

-- TABLE: app_categoria
CREATE TABLE "app_categoria" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "nombre" varchar(120) NOT NULL UNIQUE, "slug" varchar(140) NOT NULL UNIQUE, "descripcion" text NOT NULL, "icono" varchar(40) NOT NULL, "imagen_destacada" varchar(255) NOT NULL, "orden" integer unsigned NOT NULL CHECK ("orden" >= 0), "activo" bool NOT NULL);

-- TABLE: app_disponibilidadfecha
CREATE TABLE "app_disponibilidadfecha" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "fecha" date NOT NULL UNIQUE, "capacidad_maxima" integer unsigned NOT NULL CHECK ("capacidad_maxima" >= 0), "bloqueado" bool NOT NULL, "nota" varchar(200) NOT NULL, CONSTRAINT "chk_disponibilidad_capacidad_no_negativa" CHECK ("capacidad_maxima" >= 0));

-- TABLE: app_extra
CREATE TABLE "app_extra" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "nombre" varchar(120) NOT NULL UNIQUE, "tipo" varchar(20) NOT NULL, "descripcion" varchar(255) NOT NULL, "precio" decimal NOT NULL, "stock_disponible" integer unsigned NOT NULL CHECK ("stock_disponible" >= 0), "activo" bool NOT NULL, CONSTRAINT "chk_extra_precio_no_negativo" CHECK ("precio" >= '0.00'), CONSTRAINT "chk_extra_stock_no_negativo" CHECK ("stock_disponible" >= 0));

-- TABLE: app_lineapedido
CREATE TABLE "app_lineapedido" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "cantidad" integer unsigned NOT NULL CHECK ("cantidad" >= 0), "precio_unitario" decimal NOT NULL, "subtotal" decimal NOT NULL, "pedido_id" bigint NOT NULL REFERENCES "app_pedido" ("id") DEFERRABLE INITIALLY DEFERRED, "producto_id" bigint NOT NULL REFERENCES "app_producto" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "chk_linea_cantidad_positiva" CHECK ("cantidad" > 0), CONSTRAINT "chk_linea_precio_no_negativo" CHECK ("precio_unitario" >= '0.00'), CONSTRAINT "chk_linea_subtotal_no_negativo" CHECK ("subtotal" >= '0.00'));

-- TABLE: app_pedido
CREATE TABLE "app_pedido" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "codigo" varchar(24) NOT NULL UNIQUE, "nombre_cliente" varchar(120) NOT NULL, "email_contacto" varchar(150) NOT NULL, "telefono_contacto" varchar(30) NOT NULL, "fecha_reserva" date NOT NULL, "franja_horaria" varchar(40) NOT NULL, "tamano" varchar(2) NOT NULL, "numero_comensales" integer unsigned NOT NULL CHECK ("numero_comensales" >= 0), "ocasion_especial" varchar(100) NOT NULL, "estado" varchar(20) NOT NULL, "importe_base" decimal NOT NULL, "ajuste_tamano" decimal NOT NULL, "importe_extras" decimal NOT NULL, "importe_total" decimal NOT NULL, "stock_descontado" bool NOT NULL, "observaciones" text NOT NULL, "creado_en" datetime NOT NULL, "actualizado_en" datetime NOT NULL, CONSTRAINT "chk_pedido_comensales_validos" CHECK (("numero_comensales" >= 1 AND "numero_comensales" <= 200)), CONSTRAINT "chk_pedido_importe_base_no_negativo" CHECK ("importe_base" >= '0.00'), CONSTRAINT "chk_pedido_ajuste_no_negativo" CHECK ("ajuste_tamano" >= '0.00'), CONSTRAINT "chk_pedido_extras_no_negativo" CHECK ("importe_extras" >= '0.00'), CONSTRAINT "chk_pedido_total_no_negativo" CHECK ("importe_total" >= '0.00'));

-- TABLE: app_pedidoextra
CREATE TABLE "app_pedidoextra" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "cantidad" integer unsigned NOT NULL CHECK ("cantidad" >= 0), "precio_unitario" decimal NOT NULL, "subtotal" decimal NOT NULL, "extra_id" bigint NOT NULL REFERENCES "app_extra" ("id") DEFERRABLE INITIALLY DEFERRED, "pedido_id" bigint NOT NULL REFERENCES "app_pedido" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "chk_pedido_extra_cantidad_positiva" CHECK ("cantidad" > 0), CONSTRAINT "chk_pedido_extra_precio_no_negativo" CHECK ("precio_unitario" >= '0.00'), CONSTRAINT "chk_pedido_extra_subtotal_no_negativo" CHECK ("subtotal" >= '0.00'));

-- TABLE: app_producto
CREATE TABLE "app_producto" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "nombre" varchar(150) NOT NULL, "slug" varchar(160) NOT NULL UNIQUE, "descripcion" text NOT NULL, "precio_base" decimal NOT NULL, "stock_disponible" integer unsigned NOT NULL CHECK ("stock_disponible" >= 0), "imagen" varchar(255) NOT NULL, "es_personalizable" bool NOT NULL, "raciones_base" integer unsigned NOT NULL CHECK ("raciones_base" >= 0), "activo" bool NOT NULL, "creado_en" datetime NOT NULL, "categoria_id" bigint NOT NULL REFERENCES "app_categoria" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "chk_producto_precio_no_negativo" CHECK ("precio_base" >= '0.00'), CONSTRAINT "chk_producto_stock_no_negativo" CHECK ("stock_disponible" >= 0), CONSTRAINT "chk_producto_raciones_positivas" CHECK ("raciones_base" >= 1));

-- INDEX: app_lineapedido_pedido_id_df4a30c0
CREATE INDEX "app_lineapedido_pedido_id_df4a30c0" ON "app_lineapedido" ("pedido_id");

-- INDEX: app_lineapedido_producto_id_95252179
CREATE INDEX "app_lineapedido_producto_id_95252179" ON "app_lineapedido" ("producto_id");

-- INDEX: app_pedidoextra_extra_id_acfb75a2
CREATE INDEX "app_pedidoextra_extra_id_acfb75a2" ON "app_pedidoextra" ("extra_id");

-- INDEX: app_pedidoextra_pedido_id_71e00a0c
CREATE INDEX "app_pedidoextra_pedido_id_71e00a0c" ON "app_pedidoextra" ("pedido_id");

-- INDEX: app_producto_categoria_id_37d25f17
CREATE INDEX "app_producto_categoria_id_37d25f17" ON "app_producto" ("categoria_id");

