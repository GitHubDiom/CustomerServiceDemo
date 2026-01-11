-- schema.sql
-- 电商智能客服数据库 Schema
-- 创建日期: 2026-01-08
-- 数据库类型: SQLite 3.x

-- ============================================
-- 1. 用户表 (users)
-- ============================================
CREATE TABLE IF NOT EXISTS users (
    user_id VARCHAR(50) PRIMARY KEY,
    username VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    phone VARCHAR(20),
    member_level VARCHAR(20) DEFAULT '普通会员',  -- 普通会员/银卡会员/金卡会员
    points INTEGER DEFAULT 0,
    register_date DATE NOT NULL,
    total_orders INTEGER DEFAULT 0,
    total_spent DECIMAL(10, 2) DEFAULT 0.00,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 索引：提升查询性能
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_member_level ON users(member_level);

-- ============================================
-- 2. 商品表 (products)
-- ============================================
CREATE TABLE IF NOT EXISTS products (
    product_id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    category VARCHAR(50) NOT NULL,  -- 手机数码/电脑办公/家用电器/服饰/食品
    price DECIMAL(10, 2) NOT NULL,
    stock INTEGER DEFAULT 0,
    description TEXT,
    brand VARCHAR(50),
    rating DECIMAL(2, 1) DEFAULT 5.0,  -- 评分 0.0-5.0
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CHECK (rating >= 0 AND rating <= 5.0),
    CHECK (stock >= 0),
    CHECK (price > 0)
);

-- 索引：支持按分类、名称、品牌查询
CREATE INDEX IF NOT EXISTS idx_products_category ON products(category);
CREATE INDEX IF NOT EXISTS idx_products_name ON products(name);
CREATE INDEX IF NOT EXISTS idx_products_brand ON products(brand);

-- ============================================
-- 3. 订单表 (orders)
-- ============================================
CREATE TABLE IF NOT EXISTS orders (
    order_id VARCHAR(50) PRIMARY KEY,
    user_id VARCHAR(50) NOT NULL,
    order_date DATETIME NOT NULL,
    status VARCHAR(20) NOT NULL,  -- 待付款/待发货/已发货/已完成/已取消
    total_amount DECIMAL(10, 2) NOT NULL,
    products TEXT NOT NULL,  -- JSON 格式: [{"product_id": "P001", "quantity": 1, "price": 7999.00}]
    shipping_address TEXT,
    tracking_number VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    CHECK (total_amount > 0)
);

-- 索引：支持按用户、状态、日期查询
CREATE INDEX IF NOT EXISTS idx_orders_user_id ON orders(user_id);
CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status);
CREATE INDEX IF NOT EXISTS idx_orders_order_date ON orders(order_date);

-- ============================================
-- 4. 售后表 (after_sales)
-- ============================================
CREATE TABLE IF NOT EXISTS after_sales (
    ticket_id VARCHAR(50) PRIMARY KEY,
    order_id VARCHAR(50) NOT NULL,
    user_id VARCHAR(50) NOT NULL,
    type VARCHAR(20) NOT NULL,  -- 退款/换货/投诉
    reason TEXT NOT NULL,
    status VARCHAR(20) NOT NULL,  -- 待审核/已通过/已拒绝/处理中/已完成
    created_at DATETIME NOT NULL,
    resolved_at DATETIME,
    FOREIGN KEY (order_id) REFERENCES orders(order_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

-- 索引：支持按订单、用户、状态查询
CREATE INDEX IF NOT EXISTS idx_after_sales_order_id ON after_sales(order_id);
CREATE INDEX IF NOT EXISTS idx_after_sales_user_id ON after_sales(user_id);
CREATE INDEX IF NOT EXISTS idx_after_sales_status ON after_sales(status);
CREATE INDEX IF NOT EXISTS idx_after_sales_created_at ON after_sales(created_at);

-- ============================================
-- 5. 触发器：自动更新用户统计信息
-- ============================================
-- 当插入新订单时，自动更新用户的订单数和总消费
CREATE TRIGGER IF NOT EXISTS update_user_stats_after_order
AFTER INSERT ON orders
BEGIN
    UPDATE users
    SET total_orders = total_orders + 1,
        total_spent = total_spent + NEW.total_amount
    WHERE user_id = NEW.user_id;
END;

-- ============================================
-- Schema 创建完成
-- ============================================
-- 说明：
-- 1. 所有主键使用 VARCHAR 类型，便于生成有意义的 ID
-- 2. 使用 CHECK 约束确保数据合法性
-- 3. 创建索引提升高频查询性能
-- 4. 使用触发器自动维护统计信息
-- 5. 订单商品列表使用 JSON 格式存储，便于扩展
