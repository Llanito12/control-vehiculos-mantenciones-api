-- =============================================================
-- Script 2: Creación del usuario de la aplicación y sus permisos
-- Proyecto 11 - Control de Vehículos y Mantenciones
-- Ejecutar como root DESPUÉS de 01_crear_base_datos.sql
-- La contraseña debe coincidir con DB_PASSWORD del archivo .env
-- =============================================================

-- Usuario para conexiones locales y remotas
CREATE USER IF NOT EXISTS 'flota_user'@'localhost' IDENTIFIED BY 'Flota.2026';
CREATE USER IF NOT EXISTS 'flota_user'@'%' IDENTIFIED BY 'Flota.2026';

-- Permisos sólo sobre la base de datos del proyecto
GRANT ALL PRIVILEGES ON control_flota.* TO 'flota_user'@'localhost';
GRANT ALL PRIVILEGES ON control_flota.* TO 'flota_user'@'%';

-- Permiso sobre la base de pruebas que crea "python manage.py test"
GRANT ALL PRIVILEGES ON test_control_flota.* TO 'flota_user'@'localhost';

-- Aplicar los cambios de privilegios
FLUSH PRIVILEGES;
