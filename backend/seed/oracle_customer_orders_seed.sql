-- Sample source schema + data for the Customer -> Orders -> Order_Items demo flow.
-- Run against your Oracle source instance (SQL*Plus, SQLcl, or any Oracle client)
-- connected as a user allowed to CREATE TABLE in its own schema.
--
-- Deliberately includes a few rough edges to exercise the transform rules:
--   - one order with a NULL status          -> null-handling / default value
--   - one order_items row with quantity < 0 -> row filter (quantity > 0)

DROP TABLE order_items PURGE;
DROP TABLE orders PURGE;
DROP TABLE customer PURGE;

CREATE TABLE customer (
  customer_id   NUMBER PRIMARY KEY,
  name          VARCHAR2(100) NOT NULL,
  email         VARCHAR2(150),
  created_at    DATE DEFAULT SYSDATE
);

CREATE TABLE orders (
  order_id      NUMBER PRIMARY KEY,
  customer_id   NUMBER NOT NULL REFERENCES customer(customer_id),
  order_date    DATE DEFAULT SYSDATE,
  status        VARCHAR2(20)
);

CREATE TABLE order_items (
  item_id       NUMBER PRIMARY KEY,
  order_id      NUMBER NOT NULL REFERENCES orders(order_id),
  product_name  VARCHAR2(150),
  quantity      NUMBER,
  unit_price    NUMBER(10,2)
);

INSERT INTO customer (customer_id, name, email, created_at) VALUES (1, 'Ada Lovelace', 'ada@example.com', DATE '2025-01-10');
INSERT INTO customer (customer_id, name, email, created_at) VALUES (2, 'Grace Hopper', 'grace@example.com', DATE '2025-01-15');
INSERT INTO customer (customer_id, name, email, created_at) VALUES (3, 'Alan Turing', 'alan@example.com', DATE '2025-02-01');
INSERT INTO customer (customer_id, name, email, created_at) VALUES (4, 'Margaret Hamilton', NULL, DATE '2025-02-20');
INSERT INTO customer (customer_id, name, email, created_at) VALUES (5, 'Katherine Johnson', 'katherine@example.com', DATE '2025-03-05');

INSERT INTO orders (order_id, customer_id, order_date, status) VALUES (100, 1, DATE '2025-03-01', 'shipped');
INSERT INTO orders (order_id, customer_id, order_date, status) VALUES (101, 1, DATE '2025-03-12', 'pending');
INSERT INTO orders (order_id, customer_id, order_date, status) VALUES (102, 2, DATE '2025-03-15', 'shipped');
INSERT INTO orders (order_id, customer_id, order_date, status) VALUES (103, 3, DATE '2025-03-18', NULL);
INSERT INTO orders (order_id, customer_id, order_date, status) VALUES (104, 4, DATE '2025-03-20', 'cancelled');
INSERT INTO orders (order_id, customer_id, order_date, status) VALUES (105, 5, DATE '2025-04-02', 'shipped');

INSERT INTO order_items (item_id, order_id, product_name, quantity, unit_price) VALUES (1000, 100, 'Mechanical Keyboard', 1, 89.99);
INSERT INTO order_items (item_id, order_id, product_name, quantity, unit_price) VALUES (1001, 100, 'USB-C Hub', 2, 24.50);
INSERT INTO order_items (item_id, order_id, product_name, quantity, unit_price) VALUES (1002, 101, 'Monitor Stand', 1, 39.00);
INSERT INTO order_items (item_id, order_id, product_name, quantity, unit_price) VALUES (1003, 102, 'Wireless Mouse', 3, 15.25);
INSERT INTO order_items (item_id, order_id, product_name, quantity, unit_price) VALUES (1004, 102, 'Webcam', 1, 59.99);
INSERT INTO order_items (item_id, order_id, product_name, quantity, unit_price) VALUES (1005, 103, 'Desk Mat', 1, 18.00);
INSERT INTO order_items (item_id, order_id, product_name, quantity, unit_price) VALUES (1006, 104, 'Laptop Sleeve', -1, 22.00); -- filtered out (quantity <= 0)
INSERT INTO order_items (item_id, order_id, product_name, quantity, unit_price) VALUES (1007, 105, 'Noise-cancelling Headphones', 1, 199.00);
INSERT INTO order_items (item_id, order_id, product_name, quantity, unit_price) VALUES (1008, 105, 'Cable Organizer', 4, 6.75);

COMMIT;
