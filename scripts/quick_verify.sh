#!/bin/bash
# 快速数据库验证脚本

DB_PATH="data/ecommerce.db"

echo "============================================================"
echo "电商智能客服数据库快速验证"
echo "============================================================"

# 数据量验证
echo ""
echo "📊 数据统计："
echo "  用户数: $(sqlite3 $DB_PATH 'SELECT COUNT(*) FROM users;')"
echo "  商品数: $(sqlite3 $DB_PATH 'SELECT COUNT(*) FROM products;')"
echo "  订单数: $(sqlite3 $DB_PATH 'SELECT COUNT(*) FROM orders;')"
echo "  售后数: $(sqlite3 $DB_PATH 'SELECT COUNT(*) FROM after_sales;')"

# 触发器验证
echo ""
echo "⚡ 触发器验证："
inconsistent=$(sqlite3 $DB_PATH "SELECT COUNT(*) FROM users u WHERE u.total_orders != (SELECT COUNT(*) FROM orders o WHERE o.user_id = u.user_id);")
if [ "$inconsistent" -eq 0 ]; then
    echo "  ✅ 用户统计信息一致"
else
    echo "  ❌ 发现 $inconsistent 个用户统计不一致"
fi

# 外键完整性
echo ""
echo "🔗 外键完整性："
orphan_orders=$(sqlite3 $DB_PATH "SELECT COUNT(*) FROM orders WHERE user_id NOT IN (SELECT user_id FROM users);")
if [ "$orphan_orders" -eq 0 ]; then
    echo "  ✅ 所有订单关联到有效用户"
else
    echo "  ❌ 发现 $orphan_orders 个孤立订单"
fi

orphan_as=$(sqlite3 $DB_PATH "SELECT COUNT(*) FROM after_sales WHERE order_id NOT IN (SELECT order_id FROM orders);")
if [ "$orphan_as" -eq 0 ]; then
    echo "  ✅ 所有售后单关联到有效订单"
else
    echo "  ❌ 发现 $orphan_as 个孤立售后单"
fi

# 数据示例
echo ""
echo "📝 数据示例（前3条用户）："
sqlite3 -column -header $DB_PATH "SELECT user_id, username, member_level, total_orders, total_spent FROM users LIMIT 3;"

echo ""
echo "============================================================"
echo "✅ 验证完成"
echo "============================================================"
