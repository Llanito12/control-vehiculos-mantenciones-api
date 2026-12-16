-- =============================================================
-- Script 3: Consultas de verificación de usuarios, grupos y permisos
-- Proyecto 11 - Control de Vehículos y Mantenciones
--
-- Los grupos y permisos se crean con Django (no con SQL), ejecutando:
--   python manage.py migrate
--   python manage.py crear_grupos --usuarios-demo
-- Este script sólo CONSULTA las tablas de django.contrib.auth para
-- evidenciar cómo quedaron guardados en la base de datos.
-- =============================================================

USE control_flota;

-- 1. Grupos existentes
SELECT id, name AS grupo FROM auth_group ORDER BY name;

-- 2. Cantidad de permisos por grupo
SELECT g.name AS grupo, COUNT(gp.permission_id) AS total_permisos
FROM auth_group g
LEFT JOIN auth_group_permissions gp ON gp.group_id = g.id
GROUP BY g.name
ORDER BY g.name;

-- 3. Detalle de permisos por grupo (app.codename)
SELECT g.name AS grupo, CONCAT(ct.app_label, '.', p.codename) AS permiso, p.name AS descripcion
FROM auth_group g
JOIN auth_group_permissions gp ON gp.group_id = g.id
JOIN auth_permission p ON p.id = gp.permission_id
JOIN django_content_type ct ON ct.id = p.content_type_id
ORDER BY g.name, ct.app_label, p.codename;

-- 4. Usuarios y sus grupos
SELECT u.username, u.is_staff, u.is_superuser, u.is_active, g.name AS grupo
FROM auth_user u
LEFT JOIN auth_user_groups ug ON ug.user_id = u.id
LEFT JOIN auth_group g ON g.id = ug.group_id
ORDER BY u.username;

-- 5. Sesiones activas guardadas por Django (SESSION_ENGINE = db)
SELECT LEFT(session_key, 8) AS sesion, expire_date
FROM django_session
WHERE expire_date > NOW()
ORDER BY expire_date DESC;
