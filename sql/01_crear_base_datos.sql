-- =============================================================
-- Script 1: Creación de la base de datos
-- Proyecto 11 - Control de Vehículos y Mantenciones
-- Ejecutar como root (phpMyAdmin / MySQL Workbench / consola)
-- =============================================================

CREATE DATABASE IF NOT EXISTS control_flota
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

-- Las tablas NO se crean aquí: las genera Django con
--   python manage.py migrate
