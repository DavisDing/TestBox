CREATE TABLE orders (
    order_id VARCHAR(20) PRIMARY KEY,
    amount DECIMAL(12, 2) NOT NULL,
    status VARCHAR(20)
);
