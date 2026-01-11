#!/bin/bash
# 数据库验证脚本
# 功能：验证数据库结构和数据完整性

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 数据库路径
DB_PATH="data/ecommerce.db"

# 检查数据库文件是否存在
if [ ! -f "$DB_PATH" ]; then
    echo -e "${RED}❌ 数据库文件不存在: $DB_PATH${NC}"
    echo -e "${YELLOW}请先运行: python scripts/init_database.py${NC}"
    exit 1
fi

echo "============================================================"
echo -e "${BLUE}电商智能客服数据库验证${NC}"
echo "============================================================"

# 验证函数
function run_test() {
    local test_name=$1
    local sql_query=$2
    local expected_min=$3
    local expected_max=$4

    echo ""
    echo -e "${YELLOW}📋 测试: $test_name${NC}"

    result=$(sqlite3 "$DB_PATH" "$sql_query")

    if [ -z "$result" ]; then
        echo -e "${RED}  ❌ 失败: 查询无结果${NC}"
        return 1
    fi

    if [ ! -z "$expected_min" ] && [ ! -z "$expected_max" ]; then
        if [ "$result" -ge "$expected_min" ] && [ "$result" -le "$expected_max" ]; then
            echo -e "${GREEN}  ✅ 通过: $result (期望范围: $expected_min-$expected_max)${NC}"
            return 0
        else
            echo -e "${RED}  ❌ 失败: $result (期望范围: $expected_min-$expected_max)${NC}"
            return 1
        fi
    else
        echo -e "${GREEN}  ✅ 通过: $result${NC}"
        return 0
    fi
}

# 计数器
total_tests=0
passed_tests=0

# ============================================
# 1. 表结构验证
# ============================================
echo ""
echo -e "${BLUE}1️⃣  表结构验证${NC}"
echo "------------------------------------------------------------"

# 检查表是否存在
tables=("users" "products" "orders" "after_sales")
for table in "${tables[@]}"; do
    ((total_tests++))
    result=$(sqlite3 "$DB_PATH" "SELECT name FROM sqlite_master WHERE type='table' AND name='$table';")
    if [ "$result" == "$table" ]; then
        echo -e "${GREEN}✅ 表存在: $table${NC}"
        ((passed_tests++))
    else
        echo -e "${RED}❌ 表不存在: $table${NC}"
    fi
done

# ============================================
# 2. 数据数量验证
# ============================================
echo ""
echo -e "${BLUE}2️⃣  数据数量验证${NC}"
echo "------------------------------------------------------------"

((total_tests++))
run_test "用户数量" "SELECT COUNT(*) FROM users;" 50 50 && ((passed_tests++))

((total_tests++))
run_test "商品数量" "SELECT COUNT(*) FROM products;" 200 200 && ((passed_tests++))

((total_tests++))
run_test "订单数量" "SELECT COUNT(*) FROM orders;" 100 100 && ((passed_tests++))

((total_tests++))
run_test "售后数量" "SELECT COUNT(*) FROM after_sales;" 30 30 && ((passed_tests++))

# ============================================
# 3. 数据完整性验证
# ============================================
echo ""
echo -e "${BLUE}3️⃣  数据完整性验证${NC}"
echo "------------------------------------------------------------"

# 验证用户邮箱唯一性
((total_tests++))
echo -e "${YELLOW}📋 测试: 用户邮箱唯一性${NC}"
duplicate_emails=$(sqlite3 "$DB_PATH" "SELECT COUNT(*) - COUNT(DISTINCT email) FROM users;")
if [ "$duplicate_emails" -eq 0 ]; then
    echo -e "${GREEN}  ✅ 通过: 所有邮箱唯一${NC}"
    ((passed_tests++))
else
    echo -e "${RED}  ❌ 失败: 发现 $duplicate_emails 个重复邮箱${NC}"
fi

# 验证会员等级合法性
((total_tests++))
echo -e "${YELLOW}📋 测试: 会员等级合法性${NC}"
invalid_levels=$(sqlite3 "$DB_PATH" "SELECT COUNT(*) FROM users WHERE member_level NOT IN ('普通会员', '银卡会员', '金卡会员');")
if [ "$invalid_levels" -eq 0 ]; then
    echo -e "${GREEN}  ✅ 通过: 所有会员等级合法${NC}"
    ((passed_tests++))
else
    echo -e "${RED}  ❌ 失败: 发现 $invalid_levels 个非法会员等级${NC}"
fi

# 验证商品价格大于0
((total_tests++))
echo -e "${YELLOW}📋 测试: 商品价格合法性${NC}"
invalid_prices=$(sqlite3 "$DB_PATH" "SELECT COUNT(*) FROM products WHERE price <= 0;")
if [ "$invalid_prices" -eq 0 ]; then
    echo -e "${GREEN}  ✅ 通过: 所有商品价格 > 0${NC}"
    ((passed_tests++))
else
    echo -e "${RED}  ❌ 失败: 发现 $invalid_prices 个非法价格${NC}"
fi

# 验证订单金额大于0
((total_tests++))
echo -e "${YELLOW}📋 测试: 订单金额合法性${NC}"
invalid_amounts=$(sqlite3 "$DB_PATH" "SELECT COUNT(*) FROM orders WHERE total_amount <= 0;")
if [ "$invalid_amounts" -eq 0 ]; then
    echo -e "${GREEN}  ✅ 通过: 所有订单金额 > 0${NC}"
    ((passed_tests++))
else
    echo -e "${RED}  ❌ 失败: 发现 $invalid_amounts 个非法订单金额${NC}"
fi

# ============================================
# 4. 外键关系验证
# ============================================
echo ""
echo -e "${BLUE}4️⃣  外键关系验证${NC}"
echo "------------------------------------------------------------"

# 验证订单的 user_id 存在于 users 表
((total_tests++))
echo -e "${YELLOW}📋 测试: 订单用户外键完整性${NC}"
orphan_orders=$(sqlite3 "$DB_PATH" "SELECT COUNT(*) FROM orders WHERE user_id NOT IN (SELECT user_id FROM users);")
if [ "$orphan_orders" -eq 0 ]; then
    echo -e "${GREEN}  ✅ 通过: 所有订单关联到有效用户${NC}"
    ((passed_tests++))
else
    echo -e "${RED}  ❌ 失败: 发现 $orphan_orders 个孤立订单${NC}"
fi

# 验证售后的 order_id 存在于 orders 表
((total_tests++))
echo -e "${YELLOW}📋 测试: 售后订单外键完整性${NC}"
orphan_after_sales=$(sqlite3 "$DB_PATH" "SELECT COUNT(*) FROM after_sales WHERE order_id NOT IN (SELECT order_id FROM orders);")
if [ "$orphan_after_sales" -eq 0 ]; then
    echo -e "${GREEN}  ✅ 通过: 所有售后单关联到有效订单${NC}"
    ((passed_tests++))
else
    echo -e "${RED}  ❌ 失败: 发现 $orphan_after_sales 个孤立售后单${NC}"
fi

# ============================================
# 5. 触发器验证
# ============================================
echo ""
echo -e "${BLUE}5️⃣  触发器验证${NC}"
echo "------------------------------------------------------------"

# 验证用户统计信息是否正确更新
((total_tests++))
echo -e "${YELLOW}📋 测试: 用户订单统计触发器${NC}"
incorrect_stats=$(sqlite3 "$DB_PATH" "
    SELECT COUNT(*) FROM users u
    WHERE u.total_orders != (SELECT COUNT(*) FROM orders o WHERE o.user_id = u.user_id)
       OR u.total_spent != (SELECT COALESCE(SUM(o.total_amount), 0) FROM orders o WHERE o.user_id = u.user_id);
")
if [ "$incorrect_stats" -eq 0 ]; then
    echo -e "${GREEN}  ✅ 通过: 所有用户统计信息正确${NC}"
    ((passed_tests++))
else
    echo -e "${RED}  ❌ 失败: 发现 $incorrect_stats 个用户统计信息不一致${NC}"
fi

# ============================================
# 6. 业务逻辑验证
# ============================================
echo ""
echo -e "${BLUE}6️⃣  业务逻辑验证${NC}"
echo "------------------------------------------------------------"

# 验证订单状态分布
((total_tests++))
echo -e "${YELLOW}📋 测试: 订单状态分布${NC}"
echo "  订单状态统计："
sqlite3 "$DB_PATH" << 'EOSQL' | while IFS='|' read status count; do
.mode list
.separator '|'
SELECT status, COUNT(*) FROM orders GROUP BY status ORDER BY COUNT(*) DESC;
EOSQL
    echo "    - $status: $count 个"
done
echo -e "${GREEN}  ✅ 信息已显示${NC}"
((passed_tests++))

# 验证会员等级分布
((total_tests++))
echo -e "${YELLOW}📋 测试: 会员等级分布${NC}"
echo "  会员等级统计："
sqlite3 "$DB_PATH" << 'EOSQL' | while IFS='|' read level count; do
.mode list
.separator '|'
SELECT member_level, COUNT(*) FROM users GROUP BY member_level ORDER BY COUNT(*) DESC;
EOSQL
    echo "    - $level: $count 人"
done
echo -e "${GREEN}  ✅ 信息已显示${NC}"
((passed_tests++))

# ============================================
# 7. 索引验证
# ============================================
echo ""
echo -e "${BLUE}7️⃣  索引验证${NC}"
echo "------------------------------------------------------------"

((total_tests++))
echo -e "${YELLOW}📋 测试: 索引数量${NC}"
index_count=$(sqlite3 "$DB_PATH" "SELECT COUNT(*) FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%';")
if [ "$index_count" -ge 12 ]; then
    echo -e "${GREEN}  ✅ 通过: 已创建 $index_count 个索引${NC}"
    ((passed_tests++))
else
    echo -e "${RED}  ❌ 失败: 只有 $index_count 个索引 (期望至少12个)${NC}"
fi

# ============================================
# 8. 数据示例展示
# ============================================
echo ""
echo -e "${BLUE}8️⃣  数据示例展示${NC}"
echo "------------------------------------------------------------"

echo ""
echo -e "${YELLOW}👥 用户示例（前3条）:${NC}"
sqlite3 "$DB_PATH" << EOF
.mode column
.headers on
SELECT user_id, username, member_level, points, total_orders, total_spent FROM users LIMIT 3;
EOF

echo ""
echo -e "${YELLOW}📦 商品示例（前3条）:${NC}"
sqlite3 "$DB_PATH" << EOF
.mode column
.headers on
SELECT product_id, name, category, price, stock FROM products LIMIT 3;
EOF

echo ""
echo -e "${YELLOW}📋 订单示例（前3条）:${NC}"
sqlite3 "$DB_PATH" << EOF
.mode column
.headers on
SELECT order_id, user_id, status, total_amount, DATE(order_date) as date FROM orders LIMIT 3;
EOF

# ============================================
# 最终报告
# ============================================
echo ""
echo "============================================================"
echo -e "${BLUE}验证报告${NC}"
echo "============================================================"
echo -e "总测试数: ${BLUE}$total_tests${NC}"
echo -e "通过测试: ${GREEN}$passed_tests${NC}"
echo -e "失败测试: ${RED}$((total_tests - passed_tests))${NC}"

if [ "$passed_tests" -eq "$total_tests" ]; then
    echo ""
    echo -e "${GREEN}🎉 所有测试通过！数据库状态良好。${NC}"
    echo "============================================================"
    exit 0
else
    echo ""
    echo -e "${RED}⚠️  部分测试失败，请检查数据库。${NC}"
    echo "============================================================"
    exit 1
fi