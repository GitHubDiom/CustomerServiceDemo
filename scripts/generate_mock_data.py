#!/usr/bin/env python3
"""
Mock 数据生成脚本
功能：
1. 生成 50 个用户
2. 生成 200 个商品
3. 生成 100 个订单
4. 生成 30 个售后单
"""

import sqlite3
import random
import json
from datetime import datetime, timedelta
from pathlib import Path

try:
    from faker import Faker
except ImportError:
    print("❌ 缺少依赖：faker")
    print("请运行: pip install faker")
    exit(1)

# 项目根目录
ROOT_DIR = Path(__file__).parent.parent
DB_PATH = ROOT_DIR / "data" / "ecommerce.db"

# 初始化 Faker（中文）
fake = Faker('zh_CN')


class MockDataGenerator:
    """Mock 数据生成器"""

    def __init__(self, db_path: str):
        if not Path(db_path).exists():
            raise FileNotFoundError(
                f"数据库文件不存在: {db_path}\n"
                f"请先运行: python scripts/init_database.py"
            )

        self.conn = sqlite3.connect(db_path)
        self.cursor = self.conn.cursor()

        # 数据缓存（用于生成订单时引用）
        self.users = []
        self.products = []
        self.orders = []

    def generate_all(self):
        """生成所有 Mock 数据"""
        print("=" * 60)
        print("开始生成 Mock 数据")
        print("=" * 60)

        # 清空现有数据
        self._clear_existing_data()

        # 1. 生成用户（50 个）
        print("\n📦 生成用户数据...")
        self.users = self.generate_users(50)
        print(f"✅ 成功生成 {len(self.users)} 个用户")

        # 2. 生成商品（200 个）
        print("\n📦 生成商品数据...")
        self.products = self.generate_products(200)
        print(f"✅ 成功生成 {len(self.products)} 个商品")

        # 3. 生成订单（100 个）
        print("\n📦 生成订单数据...")
        self.orders = self.generate_orders(100)
        print(f"✅ 成功生成 {len(self.orders)} 个订单")

        # 4. 生成售后（30 个）
        print("\n📦 生成售后数据...")
        after_sales = self.generate_after_sales(30)
        print(f"✅ 成功生成 {len(after_sales)} 个售后单")

        # 提交事务
        self.conn.commit()

        # 修复用户统计信息（确保触发器数据一致）
        print("\n📦 修复用户统计信息...")
        self._fix_user_stats()
        print("✅ 用户统计修复完成")

        # 显示统计信息
        self._display_statistics()

        print("\n" + "=" * 60)
        print("🎉 Mock 数据生成完成！")
        print("=" * 60)

    def _clear_existing_data(self):
        """清空现有数据"""
        print("\n🧹 清空现有数据...")
        tables = ['after_sales', 'orders', 'products', 'users']
        for table in tables:
            self.cursor.execute(f"DELETE FROM {table}")
        self.conn.commit()
        print("✅ 数据清空完成")

    def generate_users(self, count: int) -> list:
        """生成用户数据"""
        member_levels = ['普通会员', '银卡会员', '金卡会员']
        users = []

        for i in range(count):
            user = {
                'user_id': f'USER{i:03d}',
                'username': fake.name(),
                'email': fake.email(),
                'phone': fake.phone_number(),
                'member_level': random.choices(
                    member_levels,
                    weights=[60, 30, 10],  # 普通:银卡:金卡 = 6:3:1
                    k=1
                )[0],
                'points': random.randint(0, 10000),
                'register_date': fake.date_between(start_date='-2y', end_date='today'),
                'total_orders': 0,  # 将通过触发器自动更新
                'total_spent': 0.00
            }
            users.append(user)

            self.cursor.execute("""
                INSERT INTO users (user_id, username, email, phone, member_level,
                                   points, register_date, total_orders, total_spent, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                user['user_id'], user['username'], user['email'], user['phone'],
                user['member_level'], user['points'], user['register_date'],
                user['total_orders'], user['total_spent'], datetime.now()
            ))

        return users

    def generate_products(self, count: int) -> list:
        """生成商品数据"""
        # 商品分类及对应品牌
        categories = {
            '手机数码': {
                'brands': ['Apple', 'Samsung', 'Huawei', 'Xiaomi', 'OPPO', 'vivo'],
                'products': ['iPhone 15', 'Galaxy S24', 'Mate 60', 'Redmi Note', 'AirPods', '充电器']
            },
            '电脑办公': {
                'brands': ['Lenovo', 'Dell', 'HP', 'Apple', 'ASUS', 'Acer'],
                'products': ['ThinkPad', 'MacBook', '显示器', '机械键盘', '鼠标', '笔记本']
            },
            '家用电器': {
                'brands': ['Haier', 'Midea', 'Gree', 'Panasonic', 'Sony', 'TCL'],
                'products': ['冰箱', '洗衣机', '空调', '电视', '微波炉', '空气净化器']
            },
            '服饰': {
                'brands': ['Nike', 'Adidas', 'Uniqlo', 'Zara', 'H&M', 'GAP'],
                'products': ['T恤', '牛仔裤', '运动鞋', '卫衣', '羽绒服', '夹克']
            },
            '食品': {
                'brands': ['三只松鼠', '百草味', '良品铺子', '来伊份', '周黑鸭', '卫龙'],
                'products': ['坚果', '薯片', '饼干', '辣条', '巧克力', '糖果']
            }
        }

        products = []
        for i in range(count):
            category = random.choice(list(categories.keys()))
            category_data = categories[category]
            brand = random.choice(category_data['brands'])
            product_name = random.choice(category_data['products'])

            product = {
                'product_id': f'P{i:03d}',
                'name': f'{brand} {product_name} {fake.random_number(digits=3)}',
                'category': category,
                'price': round(random.uniform(99, 9999), 2),
                'stock': random.randint(0, 500),
                'description': fake.text(max_nb_chars=100),
                'brand': brand,
                'rating': round(random.uniform(3.5, 5.0), 1)
            }
            products.append(product)

            self.cursor.execute("""
                INSERT INTO products (product_id, name, category, price, stock,
                                      description, brand, rating, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                product['product_id'], product['name'], product['category'],
                product['price'], product['stock'], product['description'],
                product['brand'], product['rating'], datetime.now()
            ))

        return products

    def generate_orders(self, count: int) -> list:
        """生成订单数据"""
        statuses = ['待付款', '待发货', '已发货', '已完成', '已取消']
        status_weights = [10, 20, 30, 35, 5]  # 各状态概率

        orders = []
        for i in range(count):
            user = random.choice(self.users)

            # 随机选择 1-3 个商品
            order_products = random.sample(
                self.products,
                random.randint(1, min(3, len(self.products)))
            )

            # 计算总金额
            total_amount = sum([
                p['price'] * random.randint(1, 3)
                for p in order_products
            ])

            # 订单状态
            status = random.choices(statuses, weights=status_weights, k=1)[0]

            # 订单日期（最近 90 天）
            order_date = fake.date_time_between(start_date='-90d', end_date='now')

            order = {
                'order_id': f'ORDER{datetime.now().strftime("%Y%m%d")}{i:03d}',
                'user_id': user['user_id'],
                'order_date': order_date,
                'status': status,
                'total_amount': round(total_amount, 2),
                'products': json.dumps([
                    {
                        'product_id': p['product_id'],
                        'name': p['name'],
                        'quantity': random.randint(1, 3),
                        'price': p['price']
                    }
                    for p in order_products
                ], ensure_ascii=False),
                'shipping_address': fake.address(),
                'tracking_number': f'SF{fake.random_number(digits=12)}' if status in ['已发货', '已完成'] else None
            }
            orders.append(order)

            self.cursor.execute("""
                INSERT INTO orders (order_id, user_id, order_date, status, total_amount,
                                    products, shipping_address, tracking_number, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                order['order_id'], order['user_id'], order['order_date'],
                order['status'], order['total_amount'], order['products'],
                order['shipping_address'], order['tracking_number'], datetime.now()
            ))

        return orders

    def generate_after_sales(self, count: int) -> list:
        """生成售后数据"""
        types = ['退款', '换货', '投诉']
        statuses = ['待审核', '已通过', '已拒绝', '处理中', '已完成']
        status_weights = [15, 30, 10, 20, 25]

        reasons = [
            '商品质量问题',
            '商品与描述不符',
            '收到商品破损',
            '商品发错了',
            '不想要了',
            '尺寸不合适',
            '颜色不喜欢',
            '物流太慢',
            '服务态度差',
            '其他原因'
        ]

        after_sales_list = []
        for i in range(count):
            # 随机选择一个订单
            order = random.choice(self.orders)

            # 售后创建时间在订单之后
            created_at = fake.date_time_between(
                start_date=order['order_date'],
                end_date='now'
            )

            status = random.choices(statuses, weights=status_weights, k=1)[0]

            # 如果状态是已完成，设置解决时间
            resolved_at = None
            if status in ['已完成', '已通过', '已拒绝']:
                resolved_at = created_at + timedelta(days=random.randint(1, 7))

            after_sale = {
                'ticket_id': f'AS{datetime.now().strftime("%Y%m%d")}{i:03d}',
                'order_id': order['order_id'],
                'user_id': order['user_id'],
                'type': random.choice(types),
                'reason': random.choice(reasons),
                'status': status,
                'created_at': created_at,
                'resolved_at': resolved_at
            }
            after_sales_list.append(after_sale)

            self.cursor.execute("""
                INSERT INTO after_sales (ticket_id, order_id, user_id, type,
                                         reason, status, created_at, resolved_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                after_sale['ticket_id'], after_sale['order_id'], after_sale['user_id'],
                after_sale['type'], after_sale['reason'], after_sale['status'],
                after_sale['created_at'], after_sale['resolved_at']
            ))

        return after_sales_list

    def _fix_user_stats(self):
        """修复用户统计信息（重新计算 total_orders 和 total_spent）"""
        # 获取所有用户
        self.cursor.execute("SELECT user_id FROM users")
        users = self.cursor.fetchall()

        for (user_id,) in users:
            # 计算实际的订单数和总消费
            self.cursor.execute("""
                SELECT COUNT(*), COALESCE(SUM(total_amount), 0)
                FROM orders
                WHERE user_id = ?
            """, (user_id,))

            actual_orders, actual_spent = self.cursor.fetchone()

            # 更新用户统计
            self.cursor.execute("""
                UPDATE users
                SET total_orders = ?,
                    total_spent = ?
                WHERE user_id = ?
            """, (actual_orders, actual_spent, user_id))

        self.conn.commit()

    def _display_statistics(self):
        """显示数据统计信息"""
        print("\n📊 数据统计信息：")
        print("-" * 60)

        # 用户统计
        self.cursor.execute("SELECT member_level, COUNT(*) FROM users GROUP BY member_level")
        print("\n👥 用户分布：")
        for row in self.cursor.fetchall():
            print(f"   {row[0]}: {row[1]} 人")

        # 商品统计
        self.cursor.execute("SELECT category, COUNT(*) FROM products GROUP BY category")
        print("\n📦 商品分类：")
        for row in self.cursor.fetchall():
            print(f"   {row[0]}: {row[1]} 个")

        # 订单统计
        self.cursor.execute("SELECT status, COUNT(*) FROM orders GROUP BY status")
        print("\n📋 订单状态：")
        for row in self.cursor.fetchall():
            print(f"   {row[0]}: {row[1]} 个")

        # 售后统计
        self.cursor.execute("SELECT type, COUNT(*) FROM after_sales GROUP BY type")
        print("\n🛠️  售后类型：")
        for row in self.cursor.fetchall():
            print(f"   {row[0]}: {row[1]} 个")

        # 总计统计
        self.cursor.execute("SELECT SUM(total_amount) FROM orders WHERE status != '已取消'")
        total_revenue = self.cursor.fetchone()[0] or 0
        print(f"\n💰 总订单金额: ¥{total_revenue:,.2f}")

        print("-" * 60)

    def close(self):
        """关闭数据库连接"""
        self.conn.close()


def main():
    """主函数"""
    try:
        generator = MockDataGenerator(str(DB_PATH))
        generator.generate_all()
        generator.close()

        print(f"\n📍 数据库位置: {DB_PATH.absolute()}")
        print("\n下一步：运行 streamlit run app.py 启动应用")

    except Exception as e:
        print(f"\n❌ 生成失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
