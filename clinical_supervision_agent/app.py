from __future__ import annotations

import json
import os
from datetime import datetime

import streamlit as st
from dotenv import load_dotenv

from agent_core import AgentConfig, ClinicalSupervisionAgent, to_markdown_report
from privacy import redact_pii, scan_high_risk_keywords, truncate_for_preview


load_dotenv()

st.set_page_config(
    page_title="心理咨询师临床材料整理与督导协作 Agent",
    page_icon="🧠",
    layout="wide",
)

st.title("🧠 心理咨询师临床材料整理与督导协作 Agent")
st.caption("用于咨询师材料整理、风险线索提示、个案概念化、督导准备与多场景文档生成。")

with st.expander("使用边界与伦理提醒", expanded=True):
    st.markdown(
        """
        - 本工具不替代心理咨询师、精神科医生或危机干预人员。
        - 输出不构成自动诊断或治疗决定，只作为咨询师复核和督导准备材料。
        - 真实材料请先获得必要授权，并删除姓名、电话、身份证、学校、住址等可识别信息。
        - 若材料涉及自杀、自伤、伤人、精神病性症状等高风险内容，请立即按所在机构危机流程处理。
        """
    )

with st.sidebar:
    st.header("模型配置")

    model = st.text_input(
        "模型名称",
        value=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        help="可填写支持 Chat Completions 的模型名。",
    )
    base_url = st.text_input(
        "OPENAI_BASE_URL，可选",
        value=os.getenv("OPENAI_BASE_URL", ""),
        help="如果使用 OpenAI 官方接口可留空；兼容服务可填写对应 base url。",
    )
    temperature = st.slider("temperature", 0.0, 1.0, 0.2, 0.05)
    enable_redaction = st.checkbox("运行前自动做基础隐私脱敏", value=True)

    st.divider()
    st.markdown("### 本地预扫描")
    st.caption("不调用模型，只扫描高风险关键词。")

tab_input, tab_preview = st.tabs(["输入材料", "脱敏预览 / 本地扫描"])

with tab_input:
    raw_text = st.text_area(
        "逐字稿 / 访谈记录",
        height=260,
        placeholder="粘贴来访访谈材料、咨询记录、逐字稿等。建议先人工去除姓名、电话、学校等隐私信息。",
    )

    col1, col2 = st.columns(2)
    with col1:
        scales = st.text_area(
            "量表与客观数据",
            height=160,
            placeholder="例如：SDS T分、SAS T分、睡眠、食欲、就诊史、用药史等。",
        )
    with col2:
        observations = st.text_area(
            "咨询师观察",
            height=160,
            placeholder="例如：情绪状态、眼神接触、语言组织、哭泣、沉默、回避、风险表达等。",
        )

    context = st.text_area(
        "补充背景 / 目标场景",
        height=120,
        placeholder="例如：用于高校心理中心评估、督导讨论、学校汇报、家长沟通等。",
    )

with tab_preview:
    combined = "\n".join([raw_text, scales, observations, context])
    scan = scan_high_risk_keywords(combined)

    st.subheader("高风险关键词命中")
    if scan["hit_keywords"]:
        st.warning("命中：" + "、".join(scan["hit_keywords"]))
    else:
        st.success("暂未命中本地高风险关键词。")

    st.subheader("脱敏预览")
    preview_text = redact_pii(combined) if enable_redaction else combined
    st.code(truncate_for_preview(preview_text, 1600), language="text")

run = st.button("运行完整 Agent 工作流", type="primary", use_container_width=True)

if run:
    if not os.getenv("OPENAI_API_KEY"):
        st.error("缺少 OPENAI_API_KEY。请先在 .env 文件或系统环境变量中配置。")
        st.stop()

    config = AgentConfig(
        model=model,
        base_url=base_url.strip() or None,
        temperature=temperature,
    )

    try:
        agent = ClinicalSupervisionAgent(config)
        progress = st.progress(0, text="启动 Agent 工作流……")

        with st.spinner("多 Agent 正在分析材料。较长逐字稿可能需要等待数分钟。"):
            result = agent.run(
                raw_text=raw_text,
                scales=scales,
                observations=observations,
                context=context,
                enable_redaction=enable_redaction,
            )

        progress.progress(100, text="完成")

        report_md = to_markdown_report(result)
        st.session_state["result"] = result
        st.session_state["report_md"] = report_md

    except Exception as exc:
        st.error(f"运行失败：{exc}")
        st.stop()

if "result" in st.session_state:
    result = st.session_state["result"]
    report_md = st.session_state["report_md"]

    st.success("Agent 工作流已完成。")

    view_tabs = st.tabs([
        "完整报告",
        "结构化材料",
        "风险提示",
        "个案概念化",
        "督导建议",
        "多场景文档",
        "质量复核",
        "JSON 原始结果",
    ])

    with view_tabs[0]:
        st.markdown(report_md)
        filename = f"clinical_supervision_agent_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        st.download_button(
            "下载 Markdown 报告",
            data=report_md.encode("utf-8"),
            file_name=filename,
            mime="text/markdown",
        )

    with view_tabs[1]:
        st.json(result.get("intake", {}))

    with view_tabs[2]:
        st.json(result.get("risk", {}))

    with view_tabs[3]:
        st.json(result.get("conceptualization", {}))

    with view_tabs[4]:
        st.json(result.get("supervision", {}))

    with view_tabs[5]:
        st.json(result.get("documents", {}))

    with view_tabs[6]:
        st.json(result.get("quality_review", {}))

    with view_tabs[7]:
        st.download_button(
            "下载 JSON 结果",
            data=json.dumps(result, ensure_ascii=False, indent=2).encode("utf-8"),
            file_name="clinical_supervision_agent_result.json",
            mime="application/json",
        )
        st.json(result)
