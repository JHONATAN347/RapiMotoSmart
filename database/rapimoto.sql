CREATE DATABASE IF NOT EXISTS rapimoto CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE rapimoto;

CREATE TABLE IF NOT EXISTS usuarios (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(120) NOT NULL,
  correo VARCHAR(150) NOT NULL UNIQUE,
  usuario VARCHAR(80) NOT NULL UNIQUE,
  password VARCHAR(255) NOT NULL,
  telefono VARCHAR(30) NOT NULL,
  rol ENUM('admin','cliente','conductor') NOT NULL DEFAULT 'cliente'
);

CREATE TABLE IF NOT EXISTS solicitudes (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(120) NOT NULL,
  telefono VARCHAR(30) NOT NULL,
  origen VARCHAR(255) NOT NULL,
  destino VARCHAR(255) NOT NULL,
  observaciones TEXT NULL,
  estado ENUM('Pendiente','En ruta','Finalizado','Cancelado') NOT NULL DEFAULT 'Pendiente',
  fecha TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Usuario administrador de prueba. Cambia la contraseña después del primer acceso.
INSERT INTO usuarios (nombre, correo, usuario, password, telefono, rol)
SELECT 'Administrador RapiMoto', 'admin@rapimotosmart.com', 'admin', 'Admin12345', '3000000000', 'admin'
WHERE NOT EXISTS (SELECT 1 FROM usuarios WHERE correo='admin@rapimotosmart.com');
