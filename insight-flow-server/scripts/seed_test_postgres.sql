-- Synthetic demo schema for insight-flow-test-pg (insight_demo).
-- Idempotent: drops demo tables then recreates + seeds.
-- Apply: docker exec -i insight-flow-test-pg psql -U insight -d insight_demo < scripts/seed_test_postgres.sql

BEGIN;

DROP TABLE IF EXISTS ticket_messages CASCADE;
DROP TABLE IF EXISTS support_tickets CASCADE;
DROP TABLE IF EXISTS product_reviews CASCADE;
DROP TABLE IF EXISTS payments CASCADE;
DROP TABLE IF EXISTS shipments CASCADE;
DROP TABLE IF EXISTS inventory_levels CASCADE;
DROP TABLE IF EXISTS order_items CASCADE;
DROP TABLE IF EXISTS orders CASCADE;
DROP TABLE IF EXISTS subscriptions CASCADE;
DROP TABLE IF EXISTS products CASCADE;
DROP TABLE IF EXISTS warehouses CASCADE;
DROP TABLE IF EXISTS customers CASCADE;
DROP TABLE IF EXISTS employees CASCADE;
DROP TABLE IF EXISTS departments CASCADE;
DROP TABLE IF EXISTS regions CASCADE;

-- ---------------------------------------------------------------------------
-- Org / geography
-- ---------------------------------------------------------------------------

CREATE TABLE regions (
  id SERIAL PRIMARY KEY,
  code TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  timezone TEXT NOT NULL DEFAULT 'UTC'
);

CREATE TABLE departments (
  id SERIAL PRIMARY KEY,
  name TEXT NOT NULL UNIQUE,
  cost_center TEXT NOT NULL UNIQUE
);

CREATE TABLE employees (
  id SERIAL PRIMARY KEY,
  employee_code TEXT NOT NULL UNIQUE,
  first_name TEXT NOT NULL,
  last_name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  department_id INT NOT NULL REFERENCES departments(id),
  region_id INT NOT NULL REFERENCES regions(id),
  role_title TEXT NOT NULL,
  hire_date DATE NOT NULL,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  manager_id INT REFERENCES employees(id)
);

CREATE TABLE warehouses (
  id SERIAL PRIMARY KEY,
  code TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  region_id INT NOT NULL REFERENCES regions(id),
  city TEXT NOT NULL,
  country TEXT NOT NULL,
  is_active BOOLEAN NOT NULL DEFAULT TRUE
);

-- ---------------------------------------------------------------------------
-- Commerce core
-- ---------------------------------------------------------------------------

CREATE TABLE customers (
  id SERIAL PRIMARY KEY,
  account_code TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  phone TEXT,
  company_name TEXT,
  segment TEXT NOT NULL CHECK (segment IN ('enterprise', 'smb', 'startup', 'consumer')),
  country TEXT NOT NULL,
  region_id INT NOT NULL REFERENCES regions(id),
  account_manager_id INT REFERENCES employees(id),
  lifetime_value NUMERIC(12,2) NOT NULL DEFAULT 0,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE products (
  id SERIAL PRIMARY KEY,
  sku TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  category TEXT NOT NULL,
  subcategory TEXT,
  unit_price NUMERIC(10,2) NOT NULL CHECK (unit_price >= 0),
  cost NUMERIC(10,2) NOT NULL CHECK (cost >= 0),
  is_subscription BOOLEAN NOT NULL DEFAULT FALSE,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  launched_at DATE NOT NULL DEFAULT CURRENT_DATE
);

CREATE TABLE inventory_levels (
  id SERIAL PRIMARY KEY,
  warehouse_id INT NOT NULL REFERENCES warehouses(id),
  product_id INT NOT NULL REFERENCES products(id),
  quantity_on_hand INT NOT NULL CHECK (quantity_on_hand >= 0),
  reorder_point INT NOT NULL DEFAULT 10 CHECK (reorder_point >= 0),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (warehouse_id, product_id)
);

CREATE TABLE orders (
  id SERIAL PRIMARY KEY,
  order_number TEXT NOT NULL UNIQUE,
  customer_id INT NOT NULL REFERENCES customers(id),
  sales_rep_id INT REFERENCES employees(id),
  status TEXT NOT NULL CHECK (
    status IN ('draft', 'pending', 'paid', 'shipped', 'delivered', 'cancelled', 'refunded')
  ),
  currency TEXT NOT NULL DEFAULT 'USD',
  subtotal_amount NUMERIC(12,2) NOT NULL CHECK (subtotal_amount >= 0),
  tax_amount NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (tax_amount >= 0),
  shipping_amount NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (shipping_amount >= 0),
  total_amount NUMERIC(12,2) NOT NULL CHECK (total_amount >= 0),
  ordered_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  shipped_at TIMESTAMPTZ,
  delivered_at TIMESTAMPTZ,
  notes TEXT
);

CREATE TABLE order_items (
  id SERIAL PRIMARY KEY,
  order_id INT NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
  product_id INT NOT NULL REFERENCES products(id),
  quantity INT NOT NULL CHECK (quantity > 0),
  unit_price NUMERIC(10,2) NOT NULL CHECK (unit_price >= 0),
  discount_pct NUMERIC(5,2) NOT NULL DEFAULT 0 CHECK (discount_pct >= 0 AND discount_pct <= 100),
  line_total NUMERIC(12,2) NOT NULL CHECK (line_total >= 0)
);

CREATE TABLE payments (
  id SERIAL PRIMARY KEY,
  order_id INT NOT NULL REFERENCES orders(id),
  payment_ref TEXT NOT NULL UNIQUE,
  method TEXT NOT NULL CHECK (method IN ('card', 'ach', 'wire', 'paypal', 'invoice')),
  status TEXT NOT NULL CHECK (status IN ('pending', 'authorized', 'captured', 'failed', 'refunded')),
  amount NUMERIC(12,2) NOT NULL CHECK (amount >= 0),
  currency TEXT NOT NULL DEFAULT 'USD',
  processed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  failure_reason TEXT
);

CREATE TABLE shipments (
  id SERIAL PRIMARY KEY,
  order_id INT NOT NULL REFERENCES orders(id),
  warehouse_id INT NOT NULL REFERENCES warehouses(id),
  carrier TEXT NOT NULL,
  tracking_number TEXT NOT NULL UNIQUE,
  status TEXT NOT NULL CHECK (
    status IN ('label_created', 'in_transit', 'out_for_delivery', 'delivered', 'returned')
  ),
  shipped_at TIMESTAMPTZ,
  delivered_at TIMESTAMPTZ,
  shipping_cost NUMERIC(10,2) NOT NULL DEFAULT 0
);

CREATE TABLE subscriptions (
  id SERIAL PRIMARY KEY,
  customer_id INT NOT NULL REFERENCES customers(id),
  product_id INT NOT NULL REFERENCES products(id),
  plan_code TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('trialing', 'active', 'past_due', 'cancelled', 'paused')),
  seats INT NOT NULL DEFAULT 1 CHECK (seats > 0),
  mrr NUMERIC(10,2) NOT NULL CHECK (mrr >= 0),
  started_at DATE NOT NULL,
  current_period_end DATE NOT NULL,
  cancelled_at DATE
);

CREATE TABLE product_reviews (
  id SERIAL PRIMARY KEY,
  product_id INT NOT NULL REFERENCES products(id),
  customer_id INT NOT NULL REFERENCES customers(id),
  rating INT NOT NULL CHECK (rating BETWEEN 1 AND 5),
  title TEXT,
  body TEXT,
  is_verified_purchase BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE support_tickets (
  id SERIAL PRIMARY KEY,
  ticket_number TEXT NOT NULL UNIQUE,
  customer_id INT NOT NULL REFERENCES customers(id),
  order_id INT REFERENCES orders(id),
  assignee_id INT REFERENCES employees(id),
  subject TEXT NOT NULL,
  priority TEXT NOT NULL CHECK (priority IN ('low', 'medium', 'high', 'urgent')),
  status TEXT NOT NULL CHECK (status IN ('open', 'pending', 'resolved', 'closed')),
  channel TEXT NOT NULL CHECK (channel IN ('email', 'chat', 'phone', 'portal')),
  opened_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  resolved_at TIMESTAMPTZ,
  csat_score INT CHECK (csat_score BETWEEN 1 AND 5)
);

CREATE TABLE ticket_messages (
  id SERIAL PRIMARY KEY,
  ticket_id INT NOT NULL REFERENCES support_tickets(id) ON DELETE CASCADE,
  author_type TEXT NOT NULL CHECK (author_type IN ('customer', 'agent', 'system')),
  author_employee_id INT REFERENCES employees(id),
  body TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_customers_region ON customers(region_id);
CREATE INDEX idx_customers_segment ON customers(segment);
CREATE INDEX idx_orders_customer ON orders(customer_id);
CREATE INDEX idx_orders_status ON orders(status);
CREATE INDEX idx_orders_ordered_at ON orders(ordered_at);
CREATE INDEX idx_order_items_order ON order_items(order_id);
CREATE INDEX idx_payments_order ON payments(order_id);
CREATE INDEX idx_subscriptions_customer ON subscriptions(customer_id);
CREATE INDEX idx_support_tickets_status ON support_tickets(status);
CREATE INDEX idx_product_reviews_product ON product_reviews(product_id);

-- ---------------------------------------------------------------------------
-- Seed data
-- ---------------------------------------------------------------------------

INSERT INTO regions (code, name, timezone) VALUES
  ('NA-EAST', 'North America East', 'America/New_York'),
  ('NA-WEST', 'North America West', 'America/Los_Angeles'),
  ('EU-WEST', 'Europe West', 'Europe/London'),
  ('APAC', 'Asia Pacific', 'Asia/Singapore');

INSERT INTO departments (name, cost_center) VALUES
  ('Sales', 'CC-100'),
  ('Support', 'CC-200'),
  ('Engineering', 'CC-300'),
  ('Operations', 'CC-400'),
  ('Finance', 'CC-500');

INSERT INTO employees (
  employee_code, first_name, last_name, email, department_id, region_id,
  role_title, hire_date, is_active, manager_id
) VALUES
  ('E-001', 'Maya', 'Chen', 'maya.chen@insightflow.demo', 1, 1, 'VP Sales', '2019-03-12', TRUE, NULL),
  ('E-002', 'Jordan', 'Lee', 'jordan.lee@insightflow.demo', 1, 2, 'Account Executive', '2021-06-01', TRUE, 1),
  ('E-003', 'Priya', 'Nair', 'priya.nair@insightflow.demo', 1, 3, 'Account Executive', '2020-11-15', TRUE, 1),
  ('E-004', 'Owen', 'Brooks', 'owen.brooks@insightflow.demo', 1, 4, 'Account Executive', '2022-02-20', TRUE, 1),
  ('E-005', 'Sofia', 'Martinez', 'sofia.martinez@insightflow.demo', 2, 1, 'Support Lead', '2018-09-01', TRUE, NULL),
  ('E-006', 'Noah', 'Patel', 'noah.patel@insightflow.demo', 2, 1, 'Support Specialist', '2023-01-10', TRUE, 5),
  ('E-007', 'Ava', 'Kim', 'ava.kim@insightflow.demo', 2, 3, 'Support Specialist', '2022-08-22', TRUE, 5),
  ('E-008', 'Liam', 'Nguyen', 'liam.nguyen@insightflow.demo', 4, 2, 'Warehouse Manager', '2017-04-18', TRUE, NULL),
  ('E-009', 'Emma', 'Rossi', 'emma.rossi@insightflow.demo', 3, 3, 'Staff Engineer', '2020-05-05', TRUE, NULL),
  ('E-010', 'Chris', 'Walker', 'chris.walker@insightflow.demo', 5, 1, 'Controller', '2016-12-01', TRUE, NULL);

INSERT INTO warehouses (code, name, region_id, city, country, is_active) VALUES
  ('WH-NYC', 'New York DC', 1, 'Newark', 'US', TRUE),
  ('WH-LAX', 'Los Angeles DC', 2, 'Commerce', 'US', TRUE),
  ('WH-LON', 'London DC', 3, 'Tilbury', 'UK', TRUE),
  ('WH-SIN', 'Singapore DC', 4, 'Jurong', 'SG', TRUE);

INSERT INTO customers (
  account_code, name, email, phone, company_name, segment, country, region_id,
  account_manager_id, lifetime_value, is_active, created_at, updated_at
) VALUES
  ('CUST-1001', 'Ada Lovelace', 'ada@analytical.co', '+44-20-555-0101', 'Analytical Co', 'enterprise', 'UK', 3, 3, 18450.00, TRUE, '2024-01-12 10:00:00+00', NOW()),
  ('CUST-1002', 'Alan Turing', 'alan@bletchley.io', '+44-20-555-0102', 'Bletchley IO', 'smb', 'UK', 3, 3, 4220.00, TRUE, '2024-02-03 11:30:00+00', NOW()),
  ('CUST-1003', 'Grace Hopper', 'grace@navytech.com', '+1-202-555-0103', 'NavyTech', 'enterprise', 'US', 1, 2, 31200.00, TRUE, '2023-11-20 09:15:00+00', NOW()),
  ('CUST-1004', 'Katherine Johnson', 'katherine@orbital.dev', '+1-757-555-0104', 'Orbital Dev', 'startup', 'US', 1, 2, 890.00, TRUE, '2024-06-01 14:00:00+00', NOW()),
  ('CUST-1005', 'Tim Berners-Lee', 'tim@webfoundry.org', '+44-1865-555-0105', 'Web Foundry', 'smb', 'UK', 3, 3, 2750.00, TRUE, '2024-03-18 08:45:00+00', NOW()),
  ('CUST-1006', 'Margaret Hamilton', 'margaret@apollosoft.com', '+1-617-555-0106', 'Apollo Soft', 'enterprise', 'US', 1, 2, 44100.00, TRUE, '2023-08-09 16:20:00+00', NOW()),
  ('CUST-1007', 'Linus Torvalds', 'linus@kernelworks.fi', '+358-9-555-0107', 'Kernel Works', 'smb', 'FI', 3, 3, 1560.00, TRUE, '2024-07-22 12:10:00+00', NOW()),
  ('CUST-1008', 'Barbara Liskov', 'barbara@mitlabs.edu', '+1-617-555-0108', 'MIT Labs', 'enterprise', 'US', 1, 2, 9800.00, TRUE, '2024-01-28 13:00:00+00', NOW()),
  ('CUST-1009', 'Vint Cerf', 'vint@packetnet.com', '+1-415-555-0109', 'PacketNet', 'enterprise', 'US', 2, 4, 22300.00, TRUE, '2023-09-14 10:30:00+00', NOW()),
  ('CUST-1010', 'Radia Perlman', 'radia@bridging.io', '+1-206-555-0110', 'Bridging IO', 'startup', 'US', 2, 4, 640.00, TRUE, '2024-08-05 09:00:00+00', NOW()),
  ('CUST-1011', 'Donald Knuth', 'donald@artofcode.com', '+1-650-555-0111', 'Art of Code', 'consumer', 'US', 2, 4, 320.00, TRUE, '2024-09-11 15:40:00+00', NOW()),
  ('CUST-1012', 'Jean Bartik', 'jean@eniaclabs.com', '+1-215-555-0112', 'ENIAC Labs', 'smb', 'US', 1, 2, 5100.00, TRUE, '2024-04-02 11:05:00+00', NOW()),
  ('CUST-1013', 'Edsger Dijkstra', 'edsger@pathfind.nl', '+31-20-555-0113', 'Pathfind NL', 'smb', 'NL', 3, 3, 1980.00, TRUE, '2024-05-19 07:25:00+00', NOW()),
  ('CUST-1014', 'Shafi Goldwasser', 'shafi@cryptolab.il', '+972-3-555-0114', 'Crypto Lab', 'startup', 'IL', 3, 3, 1120.00, TRUE, '2024-10-01 18:00:00+00', NOW()),
  ('CUST-1015', 'Fei-Fei Li', 'feifei@visionai.sg', '+65-6555-0115', 'Vision AI', 'enterprise', 'SG', 4, 4, 26750.00, TRUE, '2023-12-07 04:00:00+00', NOW()),
  ('CUST-1016', 'Andrew Ng', 'andrew@deeplearn.hk', '+852-5555-0116', 'DeepLearn HK', 'enterprise', 'HK', 4, 4, 38900.00, TRUE, '2023-07-21 06:30:00+00', NOW()),
  ('CUST-1017', 'Yann LeCun', 'yann@convnet.fr', '+33-1-5555-0117', 'ConvNet FR', 'smb', 'FR', 3, 3, 3440.00, TRUE, '2024-02-27 09:50:00+00', NOW()),
  ('CUST-1018', 'Geoffrey Hinton', 'geoff@backprop.ca', '+1-416-555-0118', 'Backprop CA', 'consumer', 'CA', 1, 2, 199.00, TRUE, '2024-11-03 20:15:00+00', NOW());

INSERT INTO products (sku, name, category, subcategory, unit_price, cost, is_subscription, is_active, launched_at) VALUES
  ('NB-13', 'Notebook 13"', 'Hardware', 'Laptops', 1299.00, 890.00, FALSE, TRUE, '2023-01-15'),
  ('NB-15', 'Notebook 15"', 'Hardware', 'Laptops', 1599.00, 1100.00, FALSE, TRUE, '2023-03-01'),
  ('KB-01', 'Mechanical Keyboard', 'Hardware', 'Peripherals', 149.50, 62.00, FALSE, TRUE, '2022-06-10'),
  ('MS-02', 'Precision Mouse', 'Hardware', 'Peripherals', 79.00, 28.00, FALSE, TRUE, '2022-06-10'),
  ('MON-27', '27" 4K Monitor', 'Hardware', 'Displays', 449.00, 280.00, FALSE, TRUE, '2023-05-20'),
  ('DOCK-USB', 'USB-C Dock', 'Hardware', 'Accessories', 199.00, 95.00, FALSE, TRUE, '2023-08-01'),
  ('SUB-PRO', 'Pro Analytics Sub', 'Software', 'Subscriptions', 49.00, 5.00, TRUE, TRUE, '2022-01-01'),
  ('SUB-TEAM', 'Team Analytics Sub', 'Software', 'Subscriptions', 199.00, 18.00, TRUE, TRUE, '2022-01-01'),
  ('SUB-ENT', 'Enterprise Analytics Sub', 'Software', 'Subscriptions', 799.00, 60.00, TRUE, TRUE, '2022-04-15'),
  ('ADD-OCR', 'OCR Pack Add-on', 'Software', 'Add-ons', 29.00, 3.00, TRUE, TRUE, '2023-09-01'),
  ('ADD-API', 'API Credits Pack', 'Software', 'Add-ons', 99.00, 12.00, FALSE, TRUE, '2023-09-01'),
  ('SVC-ONB', 'Onboarding Package', 'Services', 'Professional', 1500.00, 400.00, FALSE, TRUE, '2022-11-01'),
  ('SVC-TRAIN', 'Team Training Day', 'Services', 'Professional', 2500.00, 900.00, FALSE, TRUE, '2023-02-14'),
  ('CASE-NB', 'Notebook Sleeve', 'Hardware', 'Accessories', 39.00, 12.00, FALSE, TRUE, '2024-01-08'),
  ('CABLE-USB', 'USB-C Cable 2m', 'Hardware', 'Accessories', 19.00, 4.50, FALSE, TRUE, '2022-03-01');

INSERT INTO inventory_levels (warehouse_id, product_id, quantity_on_hand, reorder_point, updated_at)
SELECT w.id, p.id,
  CASE
    WHEN p.is_subscription OR p.category = 'Services' THEN 0
    WHEN w.code = 'WH-NYC' THEN 40 + (p.id * 3)
    WHEN w.code = 'WH-LAX' THEN 25 + (p.id * 2)
    WHEN w.code = 'WH-LON' THEN 18 + p.id
    ELSE 12 + p.id
  END,
  CASE WHEN p.unit_price > 500 THEN 5 ELSE 15 END,
  NOW() - ((p.id + w.id) || ' days')::interval
FROM warehouses w
CROSS JOIN products p
WHERE NOT p.is_subscription AND p.category <> 'Services';

INSERT INTO orders (
  order_number, customer_id, sales_rep_id, status, currency,
  subtotal_amount, tax_amount, shipping_amount, total_amount,
  ordered_at, shipped_at, delivered_at, notes
) VALUES
  ('ORD-2024-0001', 1, 3, 'delivered', 'USD', 1448.50, 115.88, 0.00, 1564.38, '2024-02-10 10:00:00+00', '2024-02-11 16:00:00+00', '2024-02-14 12:00:00+00', NULL),
  ('ORD-2024-0002', 2, 3, 'paid', 'USD', 49.00, 3.92, 0.00, 52.92, '2024-03-01 09:30:00+00', NULL, NULL, 'Subscription first invoice'),
  ('ORD-2024-0003', 3, 2, 'shipped', 'USD', 1498.00, 119.84, 25.00, 1642.84, '2024-03-15 14:20:00+00', '2024-03-16 11:00:00+00', NULL, NULL),
  ('ORD-2024-0004', 4, 2, 'pending', 'USD', 199.00, 15.92, 0.00, 214.92, '2024-06-05 18:00:00+00', NULL, NULL, 'Awaiting card auth'),
  ('ORD-2024-0005', 6, 2, 'delivered', 'USD', 4097.00, 327.76, 0.00, 4424.76, '2024-01-20 13:00:00+00', '2024-01-21 09:00:00+00', '2024-01-22 15:00:00+00', 'Enterprise kickoff hardware'),
  ('ORD-2024-0006', 9, 4, 'delivered', 'USD', 2397.00, 191.76, 40.00, 2628.76, '2024-04-08 17:45:00+00', '2024-04-09 10:00:00+00', '2024-04-12 19:00:00+00', NULL),
  ('ORD-2024-0007', 15, 4, 'paid', 'USD', 799.00, 63.92, 0.00, 862.92, '2024-05-12 05:00:00+00', NULL, NULL, NULL),
  ('ORD-2024-0008', 16, 4, 'delivered', 'USD', 4897.00, 391.76, 0.00, 5288.76, '2024-02-28 07:30:00+00', '2024-02-28 20:00:00+00', '2024-03-02 04:00:00+00', 'Onboarding + seats'),
  ('ORD-2024-0009', 8, 2, 'shipped', 'USD', 648.00, 51.84, 15.00, 714.84, '2024-07-01 12:00:00+00', '2024-07-02 08:00:00+00', NULL, NULL),
  ('ORD-2024-0010', 12, 2, 'delivered', 'USD', 528.50, 42.28, 12.00, 582.78, '2024-04-22 15:10:00+00', '2024-04-23 11:00:00+00', '2024-04-25 16:30:00+00', NULL),
  ('ORD-2024-0011', 5, 3, 'cancelled', 'USD', 149.50, 0.00, 0.00, 0.00, '2024-05-30 10:00:00+00', NULL, NULL, 'Customer cancelled before capture'),
  ('ORD-2024-0012', 7, 3, 'refunded', 'USD', 79.00, 6.32, 8.00, 93.32, '2024-08-01 09:00:00+00', '2024-08-01 18:00:00+00', NULL, 'DOA mouse — refunded'),
  ('ORD-2024-0013', 10, 4, 'paid', 'USD', 128.00, 10.24, 8.00, 146.24, '2024-09-14 21:00:00+00', NULL, NULL, NULL),
  ('ORD-2024-0014', 11, 4, 'delivered', 'USD', 49.00, 3.92, 0.00, 52.92, '2024-09-20 16:00:00+00', NULL, NULL, 'Digital only'),
  ('ORD-2024-0015', 13, 3, 'pending', 'USD', 448.00, 35.84, 20.00, 503.84, '2024-10-05 08:00:00+00', NULL, NULL, NULL),
  ('ORD-2024-0016', 14, 3, 'paid', 'USD', 99.00, 7.92, 0.00, 106.92, '2024-10-18 19:30:00+00', NULL, NULL, NULL),
  ('ORD-2024-0017', 17, 3, 'shipped', 'USD', 1748.00, 139.84, 30.00, 1917.84, '2024-11-02 11:00:00+00', '2024-11-03 09:00:00+00', NULL, NULL),
  ('ORD-2024-0018', 18, 2, 'draft', 'USD', 199.00, 0.00, 0.00, 199.00, '2024-11-20 22:00:00+00', NULL, NULL, 'Cart abandoned → draft'),
  ('ORD-2024-0019', 3, 2, 'delivered', 'USD', 2500.00, 200.00, 0.00, 2700.00, '2024-08-15 13:00:00+00', NULL, NULL, 'Training day invoice'),
  ('ORD-2024-0020', 1, 3, 'paid', 'USD', 828.00, 66.24, 0.00, 894.24, '2024-11-28 10:45:00+00', NULL, NULL, 'Seat expansion'),
  ('ORD-2025-0001', 6, 2, 'delivered', 'USD', 1798.00, 143.84, 25.00, 1966.84, '2025-01-10 14:00:00+00', '2025-01-11 10:00:00+00', '2025-01-14 17:00:00+00', NULL),
  ('ORD-2025-0002', 15, 4, 'shipped', 'USD', 1648.00, 131.84, 35.00, 1814.84, '2025-02-02 04:30:00+00', '2025-02-03 01:00:00+00', NULL, NULL),
  ('ORD-2025-0003', 9, 4, 'paid', 'USD', 299.00, 23.92, 0.00, 322.92, '2025-02-20 18:00:00+00', NULL, NULL, NULL),
  ('ORD-2025-0004', 16, 4, 'pending', 'USD', 1599.00, 127.92, 0.00, 1726.92, '2025-03-01 06:00:00+00', NULL, NULL, 'Quote converted'),
  ('ORD-2025-0005', 8, 2, 'delivered', 'USD', 278.00, 22.24, 10.00, 310.24, '2025-03-12 15:20:00+00', '2025-03-13 09:00:00+00', '2025-03-15 13:00:00+00', NULL);

INSERT INTO order_items (order_id, product_id, quantity, unit_price, discount_pct, line_total) VALUES
  (1, 1, 1, 1299.00, 0, 1299.00),
  (1, 3, 1, 149.50, 0, 149.50),
  (2, 7, 1, 49.00, 0, 49.00),
  (3, 1, 1, 1299.00, 0, 1299.00),
  (3, 7, 1, 49.00, 0, 49.00),
  (3, 15, 1, 150.00, 0, 150.00),
  (4, 8, 1, 199.00, 0, 199.00),
  (5, 2, 1, 1599.00, 0, 1599.00),
  (5, 5, 2, 449.00, 0, 898.00),
  (5, 12, 1, 1500.00, 0, 1500.00),
  (5, 6, 1, 199.00, 5, 189.05),
  (6, 1, 1, 1299.00, 0, 1299.00),
  (6, 2, 1, 1599.00, 10, 1439.10),
  (6, 14, 2, 39.00, 0, 78.00),
  (7, 9, 1, 799.00, 0, 799.00),
  (8, 9, 1, 799.00, 0, 799.00),
  (8, 12, 1, 1500.00, 0, 1500.00),
  (8, 2, 1, 1599.00, 0, 1599.00),
  (8, 5, 1, 449.00, 0, 449.00),
  (8, 11, 5, 99.00, 10, 445.50),
  (9, 5, 1, 449.00, 0, 449.00),
  (9, 6, 1, 199.00, 0, 199.00),
  (10, 3, 1, 149.50, 0, 149.50),
  (10, 4, 1, 79.00, 0, 79.00),
  (10, 5, 1, 449.00, 0, 449.00),
  (11, 3, 1, 149.50, 0, 149.50),
  (12, 4, 1, 79.00, 0, 79.00),
  (13, 14, 2, 39.00, 0, 78.00),
  (13, 15, 1, 19.00, 0, 19.00),
  (13, 4, 1, 79.00, 0, 79.00),
  (14, 7, 1, 49.00, 0, 49.00),
  (15, 5, 1, 449.00, 0, 449.00),
  (16, 11, 1, 99.00, 0, 99.00),
  (17, 1, 1, 1299.00, 0, 1299.00),
  (17, 5, 1, 449.00, 0, 449.00),
  (18, 8, 1, 199.00, 0, 199.00),
  (19, 13, 1, 2500.00, 0, 2500.00),
  (20, 8, 1, 199.00, 0, 199.00),
  (20, 10, 1, 29.00, 0, 29.00),
  (20, 9, 1, 799.00, 25, 599.25),
  (21, 1, 1, 1299.00, 0, 1299.00),
  (21, 6, 1, 199.00, 0, 199.00),
  (21, 14, 1, 39.00, 0, 39.00),
  (21, 15, 2, 19.00, 0, 38.00),
  (22, 2, 1, 1599.00, 0, 1599.00),
  (22, 7, 1, 49.00, 0, 49.00),
  (23, 8, 1, 199.00, 0, 199.00),
  (23, 11, 1, 99.00, 0, 99.00),
  (24, 2, 1, 1599.00, 0, 1599.00),
  (25, 3, 1, 149.50, 0, 149.50),
  (25, 4, 1, 79.00, 0, 79.00),
  (25, 14, 1, 39.00, 0, 39.00);

INSERT INTO payments (order_id, payment_ref, method, status, amount, currency, processed_at, failure_reason) VALUES
  (1, 'pay_ada_001', 'card', 'captured', 1564.38, 'USD', '2024-02-10 10:05:00+00', NULL),
  (2, 'pay_alan_001', 'card', 'captured', 52.92, 'USD', '2024-03-01 09:31:00+00', NULL),
  (3, 'pay_grace_001', 'invoice', 'captured', 1642.84, 'USD', '2024-03-15 14:25:00+00', NULL),
  (4, 'pay_kath_001', 'card', 'pending', 214.92, 'USD', '2024-06-05 18:01:00+00', NULL),
  (5, 'pay_marg_001', 'wire', 'captured', 4424.76, 'USD', '2024-01-20 13:30:00+00', NULL),
  (6, 'pay_vint_001', 'card', 'captured', 2628.76, 'USD', '2024-04-08 17:50:00+00', NULL),
  (7, 'pay_fei_001', 'ach', 'captured', 862.92, 'USD', '2024-05-12 05:10:00+00', NULL),
  (8, 'pay_andrew_001', 'wire', 'captured', 5288.76, 'USD', '2024-02-28 07:45:00+00', NULL),
  (9, 'pay_barb_001', 'card', 'captured', 714.84, 'USD', '2024-07-01 12:05:00+00', NULL),
  (10, 'pay_jean_001', 'paypal', 'captured', 582.78, 'USD', '2024-04-22 15:15:00+00', NULL),
  (11, 'pay_tim_001', 'card', 'failed', 149.50, 'USD', '2024-05-30 10:02:00+00', 'insufficient_funds'),
  (12, 'pay_linus_001', 'card', 'captured', 93.32, 'USD', '2024-08-01 09:05:00+00', NULL),
  (12, 'pay_linus_001_rf', 'card', 'refunded', 93.32, 'USD', '2024-08-05 11:00:00+00', NULL),
  (13, 'pay_radia_001', 'card', 'captured', 146.24, 'USD', '2024-09-14 21:05:00+00', NULL),
  (14, 'pay_don_001', 'card', 'captured', 52.92, 'USD', '2024-09-20 16:05:00+00', NULL),
  (16, 'pay_shafi_001', 'card', 'captured', 106.92, 'USD', '2024-10-18 19:35:00+00', NULL),
  (17, 'pay_yann_001', 'card', 'authorized', 1917.84, 'USD', '2024-11-02 11:05:00+00', NULL),
  (19, 'pay_grace_002', 'invoice', 'captured', 2700.00, 'USD', '2024-08-15 13:10:00+00', NULL),
  (20, 'pay_ada_002', 'card', 'captured', 894.24, 'USD', '2024-11-28 10:50:00+00', NULL),
  (21, 'pay_marg_002', 'wire', 'captured', 1966.84, 'USD', '2025-01-10 14:10:00+00', NULL),
  (22, 'pay_fei_002', 'ach', 'captured', 1814.84, 'USD', '2025-02-02 04:40:00+00', NULL),
  (23, 'pay_vint_002', 'card', 'captured', 322.92, 'USD', '2025-02-20 18:05:00+00', NULL),
  (24, 'pay_andrew_002', 'wire', 'pending', 1726.92, 'USD', '2025-03-01 06:05:00+00', NULL),
  (25, 'pay_barb_002', 'card', 'captured', 310.24, 'USD', '2025-03-12 15:25:00+00', NULL);

INSERT INTO shipments (order_id, warehouse_id, carrier, tracking_number, status, shipped_at, delivered_at, shipping_cost) VALUES
  (1, 3, 'DHL', 'DHL-UK-10001', 'delivered', '2024-02-11 16:00:00+00', '2024-02-14 12:00:00+00', 18.50),
  (3, 1, 'UPS', 'UPS-US-10003', 'in_transit', '2024-03-16 11:00:00+00', NULL, 25.00),
  (5, 1, 'FedEx', 'FDX-US-10005', 'delivered', '2024-01-21 09:00:00+00', '2024-01-22 15:00:00+00', 0.00),
  (6, 2, 'UPS', 'UPS-US-10006', 'delivered', '2024-04-09 10:00:00+00', '2024-04-12 19:00:00+00', 40.00),
  (8, 4, 'DHL', 'DHL-SG-10008', 'delivered', '2024-02-28 20:00:00+00', '2024-03-02 04:00:00+00', 55.00),
  (9, 1, 'UPS', 'UPS-US-10009', 'out_for_delivery', '2024-07-02 08:00:00+00', NULL, 15.00),
  (10, 1, 'USPS', 'USPS-10010', 'delivered', '2024-04-23 11:00:00+00', '2024-04-25 16:30:00+00', 12.00),
  (12, 3, 'DHL', 'DHL-EU-10012', 'returned', '2024-08-01 18:00:00+00', NULL, 8.00),
  (17, 3, 'DHL', 'DHL-EU-10017', 'in_transit', '2024-11-03 09:00:00+00', NULL, 30.00),
  (21, 1, 'FedEx', 'FDX-US-10021', 'delivered', '2025-01-11 10:00:00+00', '2025-01-14 17:00:00+00', 25.00),
  (22, 4, 'DHL', 'DHL-SG-10022', 'in_transit', '2025-02-03 01:00:00+00', NULL, 35.00),
  (25, 1, 'UPS', 'UPS-US-10025', 'delivered', '2025-03-13 09:00:00+00', '2025-03-15 13:00:00+00', 10.00);

INSERT INTO subscriptions (
  customer_id, product_id, plan_code, status, seats, mrr, started_at, current_period_end, cancelled_at
) VALUES
  (1, 9, 'ent-annual', 'active', 25, 799.00, '2024-02-01', '2025-12-31', NULL),
  (2, 7, 'pro-monthly', 'active', 1, 49.00, '2024-03-01', '2025-04-01', NULL),
  (3, 9, 'ent-annual', 'active', 40, 799.00, '2024-03-15', '2026-03-15', NULL),
  (4, 8, 'team-monthly', 'trialing', 5, 199.00, '2024-06-05', '2024-06-19', NULL),
  (6, 9, 'ent-annual', 'active', 60, 799.00, '2023-08-09', '2026-08-09', NULL),
  (8, 8, 'team-monthly', 'active', 8, 199.00, '2024-01-28', '2025-04-28', NULL),
  (9, 8, 'team-monthly', 'active', 12, 199.00, '2023-09-14', '2025-04-14', NULL),
  (11, 7, 'pro-monthly', 'cancelled', 1, 49.00, '2024-09-20', '2024-11-20', '2024-11-18'),
  (15, 9, 'ent-annual', 'active', 30, 799.00, '2023-12-07', '2025-12-07', NULL),
  (16, 9, 'ent-annual', 'active', 50, 799.00, '2023-07-21', '2026-07-21', NULL),
  (17, 8, 'team-monthly', 'past_due', 6, 199.00, '2024-02-27', '2025-03-27', NULL),
  (5, 7, 'pro-monthly', 'paused', 1, 49.00, '2024-03-18', '2025-01-18', NULL),
  (10, 10, 'ocr-addon', 'active', 1, 29.00, '2024-09-14', '2025-04-14', NULL),
  (14, 7, 'pro-monthly', 'active', 1, 49.00, '2024-10-01', '2025-04-01', NULL);

INSERT INTO product_reviews (product_id, customer_id, rating, title, body, is_verified_purchase, created_at) VALUES
  (1, 1, 5, 'Excellent build', 'Light and fast enough for daily analysis work.', TRUE, '2024-02-20 12:00:00+00'),
  (1, 3, 4, 'Solid laptop', 'Battery life is good; wish the trackpad was larger.', TRUE, '2024-03-25 09:00:00+00'),
  (3, 1, 5, 'Clicky perfection', 'Best keyboard we have bought for the office.', TRUE, '2024-02-21 08:00:00+00'),
  (5, 6, 5, 'Color accurate', 'Great for reviewing charts on the big screen.', TRUE, '2024-01-28 16:00:00+00'),
  (7, 2, 4, 'Useful Pro plan', 'Enough for solo use; export could be faster.', TRUE, '2024-04-01 10:00:00+00'),
  (8, 8, 5, 'Team loves it', 'Scheduling reports saved us hours each week.', TRUE, '2024-03-01 11:00:00+00'),
  (9, 15, 5, 'Enterprise ready', 'SSO and audit logs were the deciding factors.', TRUE, '2024-06-01 05:00:00+00'),
  (4, 7, 2, 'Stopped working', 'Failed after two weeks; support replaced it.', TRUE, '2024-08-10 14:00:00+00'),
  (2, 16, 5, 'Powerful 15"', 'Handles large CSV prep without sweating.', TRUE, '2024-03-10 07:00:00+00'),
  (12, 6, 5, 'Smooth onboarding', 'Implementation partner was excellent.', TRUE, '2024-02-05 13:00:00+00'),
  (11, 16, 3, 'Credits burn fast', 'Useful but pricing needs clearer tiers.', TRUE, '2024-04-02 06:00:00+00'),
  (6, 9, 4, 'Does the job', 'One cable desk setup finally.', TRUE, '2024-04-20 19:00:00+00');

INSERT INTO support_tickets (
  ticket_number, customer_id, order_id, assignee_id, subject, priority, status, channel,
  opened_at, resolved_at, csat_score
) VALUES
  ('TCK-1001', 7, 12, 6, 'Mouse DOA on arrival', 'high', 'resolved', 'email', '2024-08-02 10:00:00+00', '2024-08-05 11:30:00+00', 4),
  ('TCK-1002', 4, 4, 7, 'Card authorization stuck', 'medium', 'open', 'chat', '2024-06-06 09:00:00+00', NULL, NULL),
  ('TCK-1003', 17, NULL, 6, 'Invoice past due — payment method expired', 'urgent', 'pending', 'email', '2025-03-20 08:00:00+00', NULL, NULL),
  ('TCK-1004', 2, 2, 7, 'How to schedule weekly report?', 'low', 'closed', 'portal', '2024-03-05 15:00:00+00', '2024-03-05 16:20:00+00', 5),
  ('TCK-1005', 11, 14, 6, 'Cancel Pro subscription', 'medium', 'resolved', 'email', '2024-11-15 12:00:00+00', '2024-11-18 09:00:00+00', 3),
  ('TCK-1006', 3, 3, 5, 'Missing monitor cable in shipment', 'high', 'resolved', 'phone', '2024-03-18 14:00:00+00', '2024-03-19 10:00:00+00', 5),
  ('TCK-1007', 10, 13, 7, 'Wrong sleeve size shipped', 'medium', 'open', 'chat', '2024-09-16 20:00:00+00', NULL, NULL),
  ('TCK-1008', 15, 7, 5, 'SSO provisioning delay', 'high', 'resolved', 'email', '2024-05-13 03:00:00+00', '2024-05-14 08:00:00+00', 4),
  ('TCK-1009', 1, 20, 6, 'Seat count not reflected in billing', 'medium', 'pending', 'portal', '2024-11-29 11:00:00+00', NULL, NULL),
  ('TCK-1010', 18, 18, 7, 'Cannot complete checkout', 'low', 'closed', 'chat', '2024-11-21 08:00:00+00', '2024-11-21 08:40:00+00', 4);

INSERT INTO ticket_messages (ticket_id, author_type, author_employee_id, body, created_at) VALUES
  (1, 'customer', NULL, 'The Precision Mouse arrived dead — no LED, not detected.', '2024-08-02 10:00:00+00'),
  (1, 'agent', 6, 'Sorry about that. We will issue an RMA and refund.', '2024-08-02 11:15:00+00'),
  (1, 'system', NULL, 'Refund payment pay_linus_001_rf captured.', '2024-08-05 11:00:00+00'),
  (1, 'agent', 6, 'Refund completed. Ticket resolved.', '2024-08-05 11:30:00+00'),
  (2, 'customer', NULL, 'Checkout says pending forever after entering card.', '2024-06-06 09:00:00+00'),
  (2, 'agent', 7, 'Looking into the payment gateway auth hold now.', '2024-06-06 09:20:00+00'),
  (3, 'system', NULL, 'Subscription marked past_due after failed renewal.', '2025-03-20 08:00:00+00'),
  (3, 'agent', 6, 'Please update the card on file to restore Team plan.', '2025-03-20 09:10:00+00'),
  (4, 'customer', NULL, 'Where do I set a weekly schedule for my Postgres source?', '2024-03-05 15:00:00+00'),
  (4, 'agent', 7, 'Open Data sources → Schedules → New schedule, set weekly UTC.', '2024-03-05 15:25:00+00'),
  (4, 'customer', NULL, 'Worked, thanks!', '2024-03-05 16:00:00+00'),
  (5, 'customer', NULL, 'Please cancel at period end.', '2024-11-15 12:00:00+00'),
  (5, 'agent', 6, 'Cancelled. Access remains until 2024-11-20.', '2024-11-18 09:00:00+00'),
  (6, 'customer', NULL, 'Monitor box had no USB-C cable.', '2024-03-18 14:00:00+00'),
  (6, 'agent', 5, 'Shipping a cable overnight from NYC DC.', '2024-03-18 15:00:00+00'),
  (8, 'customer', NULL, 'IdP mapping still incomplete after go-live.', '2024-05-13 03:00:00+00'),
  (8, 'agent', 5, 'Provisioning finished; please retry login.', '2024-05-14 08:00:00+00'),
  (9, 'customer', NULL, 'We bought seats but billing still shows old count.', '2024-11-29 11:00:00+00'),
  (9, 'agent', 6, 'Escalated to Finance — reconciling invoice ORD-2024-0020.', '2024-11-29 12:30:00+00'),
  (10, 'customer', NULL, 'Draft order will not convert to paid.', '2024-11-21 08:00:00+00'),
  (10, 'agent', 7, 'Session cookie expired mid-checkout; try again with a fresh cart.', '2024-11-21 08:25:00+00');

COMMIT;
