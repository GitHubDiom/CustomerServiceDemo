#!/bin/bash
# 快速启动脚本

echo "======================================"
echo "电商智能客服 Agent - 快速启动"
echo "======================================"
echo ""

# 1. 检查 Python 版本
echo "1. 检查 Python 版本..."
python3 --version

if [ $? -ne 0 ]; then
    echo "❌ 未找到 Python 3，请先安装 Python 3.10+"
    exit 1
fi

# 2. 检查 .env 文件
echo ""
echo "2. 检查环境变量配置..."
if [ ! -f .env ]; then
    echo "⚠️  未找到 .env 文件"
    echo "📝 正在创建 .env 文件（请填入你的 API Key）..."
    cp .env.example .env
    echo ""
    echo "❗ 请编辑 .env 文件，填入你的 ANTHROPIC_API_KEY"
    echo "   然后重新运行此脚本"
    exit 1
else
    echo "✅ .env 文件已存在"
fi

# 3. 检查数据库
echo ""
echo "3. 检查数据库..."
if [ ! -f data/ecommerce.db ]; then
    echo "⚠️  数据库不存在，正在初始化..."
    python3 scripts/init_database.py
    python3 scripts/generate_mock_data.py
else
    echo "✅ 数据库已存在"
fi

# 4. 检查依赖
echo ""
echo "4. 检查依赖..."
if ! python3 -c "import streamlit" 2>/dev/null; then
    echo "⚠️  依赖未安装，正在安装..."
    pip install -r requirements.txt
else
    echo "✅ 依赖已安装"
fi

# 5. 启动应用
echo ""
echo "======================================"
echo "🚀 启动应用..."
echo "======================================"
echo ""

streamlit run app.py
