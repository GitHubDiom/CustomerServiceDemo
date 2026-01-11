#!/usr/bin/env python3
"""
电商智能客服 Agent - Streamlit UI
"""

import streamlit as st
import sys
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from src.orchestrator import ConversationOrchestrator
from src.utils import config, logger


# 页面配置
st.set_page_config(
    page_title="电商智能客服 Agent",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)


def init_session_state():
    """初始化会话状态"""
    if "messages" not in st.session_state:
        st.session_state.messages = []

    if "debug_mode" not in st.session_state:
        st.session_state.debug_mode = False

    if "orchestrator" not in st.session_state:
        # 验证配置
        is_valid, error_msg = config.validate()
        if not is_valid:
            st.error(f"配置错误: {error_msg}")
            st.stop()

        try:
            st.session_state.orchestrator = ConversationOrchestrator()
            logger.info("Orchestrator 初始化成功")
        except Exception as e:
            st.error(f"初始化失败: {e}")
            logger.error(f"初始化失败: {e}", exc_info=True)
            st.stop()


def display_sidebar():
    """显示侧边栏"""
    with st.sidebar:
        st.title("🤖 智能客服")

        st.markdown("---")

        # 功能介绍
        st.subheader("💡 功能介绍")
        st.markdown("""
        我可以帮您：
        - 📦 查询订单状态和物流
        - 🛍️ 查询商品库存和价格
        - 🔄 处理售后服务
        - 👤 查询用户信息
        - ❓ 回答常见问题
        """)

        st.markdown("---")

        # 示例问题
        st.subheader("💬 示例问题")
        example_questions = [
            "我最近一周的订单有哪些？",
            "iPhone 15 还有货吗？",
            "我的会员等级是什么？",
            "配送时效是多久？"
        ]

        for question in example_questions:
            if st.button(question, key=f"example_{question}"):
                st.session_state.example_question = question

        st.markdown("---")

        # Debug 模式开关
        st.subheader("🐛 调试模式")
        debug_mode = st.toggle(
            "启用 Debug 模式",
            value=st.session_state.debug_mode,
            help="开启后显示意图识别、置信度、SQL 语句等调试信息"
        )
        if debug_mode != st.session_state.debug_mode:
            st.session_state.debug_mode = debug_mode
            st.rerun()

        st.markdown("---")

        # # 操作按钮
        # st.subheader("⚙️ 操作")

        # if st.button("🗑️ 清空对话", key="clear_chat"):
        #     st.session_state.messages = []
        #     if "orchestrator" in st.session_state:
        #         st.session_state.orchestrator.reset_conversation()
        #     st.rerun()

        # if st.button("📥 导出对话", key="export_chat"):
        #     if "orchestrator" in st.session_state:
        #         exported = st.session_state.orchestrator.export_conversation()
        #         st.download_button(
        #             label="下载对话历史",
        #             data=str(exported),
        #             file_name=f"conversation_{exported['session_id']}.txt",
        #             mime="text/plain"
        #         )

        # st.markdown("---")

        # 配置信息
        with st.expander("🔧 配置信息"):
            st.text(f"模型: {config.LLM_MODEL}")
            st.text(f"数据库: {config.DATABASE_PATH}")
            st.text(f"日志级别: {config.LOG_LEVEL}")


def display_message(message: dict):
    """
    显示单条消息

    参数:
        message: 消息字典
    """
    role = message["role"]
    content = message["content"]

    with st.chat_message(role):
        st.markdown(content)

        # 显示元数据（仅助手消息且在 Debug 模式下）
        if role == "assistant" and "metadata" in message and st.session_state.get("debug_mode", False):
            metadata = message["metadata"]

            # 显示意图和置信度
            if "intent" in metadata:
                intent_label = {
                    "order_query": "订单查询",
                    "product_query": "商品咨询",
                    "after_sales": "售后服务",
                    "user_info": "用户信息",
                    "general_qa": "通用问答"
                }.get(metadata["intent"], metadata["intent"])

                confidence = metadata.get("confidence", 0)

                col1, col2 = st.columns(2)
                with col1:
                    st.caption(f"🎯 意图: {intent_label}")
                with col2:
                    st.caption(f"📊 置信度: {confidence:.2%}")

            # 显示 SQL（可折叠）
            if metadata.get("sql"):
                with st.expander("🔍 查看 SQL"):
                    st.code(metadata["sql"], language="sql")

            # 显示执行时间
            if "execution_time" in metadata and metadata["execution_time"] is not None:
                st.caption(f"⏱️ 执行时间: {metadata['execution_time']:.2f}s")


def main():
    """主函数"""
    # 初始化会话状态
    init_session_state()

    # 显示侧边栏
    display_sidebar()

    # 主标题
    st.title("🤖 电商智能客服 Agent")
    st.caption("基于 Claude + LangChain 的智能对话系统")

    # 显示对话历史
    for message in st.session_state.messages:
        display_message(message)

    # 获取用户输入（示例问题或手动输入）
    prompt = None

    # 处理示例问题
    if "example_question" in st.session_state:
        prompt = st.session_state.example_question
        del st.session_state.example_question

    # 获取手动输入
    user_input = st.chat_input("请输入您的问题...")
    if user_input:
        prompt = user_input

    # 处理用户输入
    if prompt:
        # 添加用户消息
        st.session_state.messages.append({"role": "user", "content": prompt})

        # 显示用户消息
        with st.chat_message("user"):
            st.markdown(prompt)

        # 调用 Orchestrator 处理
        with st.chat_message("assistant"):
            with st.spinner("思考中..."):
                try:
                    response = st.session_state.orchestrator.process(prompt)

                    # 显示回复
                    st.markdown(response["text"])

                    # 显示元数据
                    metadata = {
                        "intent": response.get("intent"),
                        "confidence": response.get("confidence"),
                        "sql": response.get("sql"),
                        "execution_time": response.get("metadata", {}).get("execution_time")
                    }

                    # 显示元数据（仅在 Debug 模式下）
                    if st.session_state.get("debug_mode", False):
                        # 显示意图和置信度
                        if metadata["intent"]:
                            intent_label = {
                                "order_query": "订单查询",
                                "product_query": "商品咨询",
                                "after_sales": "售后服务",
                                "user_info": "用户信息",
                                "general_qa": "通用问答"
                            }.get(metadata["intent"], metadata["intent"])

                            col1, col2 = st.columns(2)
                            with col1:
                                st.caption(f"🎯 意图: {intent_label}")
                            with col2:
                                st.caption(f"📊 置信度: {metadata['confidence']:.2%}")

                        # 显示 SQL
                        if metadata["sql"]:
                            with st.expander("🔍 查看 SQL"):
                                st.code(metadata["sql"], language="sql")

                        # 显示执行时间
                        if metadata.get("execution_time") is not None:
                            st.caption(f"⏱️ 执行时间: {metadata['execution_time']:.2f}s")

                    # 保存助手消息
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": response["text"],
                        "metadata": metadata
                    })

                    # 强制重新运行以刷新UI，避免显示重复消息
                    st.rerun()

                except Exception as e:
                    st.error(f"处理失败: {e}")
                    logger.error(f"处理失败: {e}", exc_info=True)


if __name__ == "__main__":
    main()
