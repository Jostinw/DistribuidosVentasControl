CREATE DATABASE IF NOT EXISTS ventas_db;
USE ventas_db;

CREATE TABLE IF NOT EXISTS productos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(255) NOT NULL,
    descripcion TEXT,
    precio DECIMAL(10, 2) NOT NULL,
    stock INT NOT NULL,
    CONSTRAINT check_stock CHECK (stock >= 0)
);

CREATE TABLE IF NOT EXISTS pedidos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_id CHAR(36) NOT NULL UNIQUE,
    cliente_email VARCHAR(255) NOT NULL,
    producto_id INT NOT NULL,
    cantidad INT NOT NULL,
    estado ENUM('PENDING', 'COMPLETED', 'OUT_OF_STOCK', 'FAILED') NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (producto_id) REFERENCES productos(id)
);

CREATE INDEX idx_order_id ON pedidos(order_id);

INSERT INTO productos (nombre, descripcion, precio, stock) VALUES
('Laptop Pro 15', 'Laptop de alto rendimiento', 1500.00, 10),
('Smartphone X', 'Teléfono de última generación', 800.00, 20),
('Auriculares Inalámbricos', 'Auriculares con cancelación de ruido', 150.00, 50),
('Monitor 27"', 'Monitor 4K', 300.00, 15),
('Teclado Mecánico', 'Teclado mecánico RGB', 100.00, 30);
