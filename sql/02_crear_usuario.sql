-- =============================================================
-- Script 2: Creación del usuario de la aplicación y sus permisos
-- Proyecto 11 - Control de Vehículos y Mantenciones
-- Ejecutar como root DESPUÉS de 01_crear_base_datos.sql
--
-- IMPORTANTE: reemplace 'cambie_esta_password' por la misma contraseña
-- que puso en DB_PASSWORD de su archivo .env (que NO se sube a GitHub).
-- =============================================================

-- Usuario para conexiones locales y remotas
CREATE USER IF NOT EXISTS 'flota_user'@'localhost' IDENTIFIED BY 'cambie_esta_password';
CREATE USER IF NOT EXISTS 'flota_user'@'%' IDENTIFIED BY 'cambie_esta_password';

-- Permisos sólo sobre la base de datos del proyecto (principio de mínimo privilegio:
-- el usuario no puede ver ni modificar otras bases del servidor)
GRANT ALL PRIVILEGES ON control_flota.* TO 'flota_user'@'localhost';
GRANT ALL PRIVILEGES ON control_flota.* TO 'flota_user'@'%';

-- Permiso sobre la base de pruebas que crea "python manage.py test"
GRANT ALL PRIVILEGES ON test_control_flota.* TO 'flota_user'@'localhost';

-- Aplicar los cambios de privilegios
FLUSH PRIVILEGES;

-- Verificación
SHOW GRANTS FOR 'flota_user'@'localhost';
