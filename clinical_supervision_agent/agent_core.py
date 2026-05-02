"""
多 Agent 编排核心。

默认使用 OpenAI Chat Completions 兼容接口。
如果你的模型服务兼容 OpenAI API，可以通过 OPENAI_BASE_URL 指向对应服务。
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any, Dict, Optional

from dotenv import load_dotenv
from openai import OpenAI

from prompts import (
    SYSTEM_BASE,
    INTAKE_PROMPT,
    RISK_PROMPT,
    CONCEPTUALIZATION_PROMPT,
    SUPERVISION_PROMPT,
    DOCUMENT_PROMPT,
    QUALITY_REVIEW_PROMPT,
)
from schemas import (
    INTAKE_SCHEMA,
    RISK_SCHEMA,
    CONCEPTUALIZATION_SCHEMA,
    SUPERVISION_SCHEMA,
    DOCUMENT_SCHEMA,
    QUALITY_REVIEW_SCHEMA,
)
from privacy import build_material, redact_pii, scan_high_risk_keywords


load_dotenv()


@dataclass
class AgentConfig:
    model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    api_key: Optional[str] = os.getenv("OPENAI_API_KEY")
    base_url: Optional[str] = os.getenv("OPENAI_BASE_URL") or None
    temperature: float = 0.2
    timeout: int = 120


class ClinicalSupervisionAgent:
    def __init__(self, config: Optional[AgentConfig] = None):
        self.config = config or AgentConfig()
        if not self.config.api_key:
            raise ValueError("缺少 OPENAI_API_KEY。请在 .env 文件或环境变量中配置。")

        kwargs: Dict[str, Any] = {
            "api_key": self.config.api_key,
            "timeout": self.config.timeout,
        }
        if self.config.base_url:
            kwargs["base_url"] = self.config.base_url

        self.client = OpenAI(**kwargs)

    def _call_json_agent(
        self,
        agent_name: str,
        instruction: str,
        payload: str,
        schema: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        调用一个子 Agent，并尽量约束输出为 JSON。

        先尝试 json_schema 结构化输出；
        如果所用模型或服务不支持，则回退为 json_object，并把 schema 放入提示词。
        """
        messages = [
            {"role": "system", "content": SYSTEM_BASE},
            {"role": "system", "content": instruction},
            {"role": "user", "content": payload},
        ]

        try:
            response = self.client.chat.completions.create(
                model=self.config.model,
                messages=messages,
                temperature=self.config.temperature,
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": agent_name,
                        "schema": schema,
                        "strict": True,
                    },
                },
            )
        except Exception:
            fallback_messages = messages + [
                {
                    "role": "system",
                    "content": (
                        "你的输出必须是合法 JSON。请尽量符合这个 JSON Schema：\n"
                        + json.dumps(schema, ensure_ascii=False)
                    ),
                }
            ]
            response = self.client.chat.completions.create(
                model=self.config.model,
                messages=fallback_messages,
                temperature=self.config.temperature,
                response_format={"type": "json_object"},
            )

        content = response.choices[0].message.content or "{}"

        try:
            return json.loads(content)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{agent_name} 输出不是合法 JSON：{content[:800]}") from exc

    def run(
        self,
        raw_text: str,
        scales: str = "",
        observations: str = "",
        context: str = "",
        enable_redaction: bool = True,
    ) -> Dict[str, Any]:
        """
        运行完整工作流。
        """
        if not raw_text.strip() and not scales.strip() and not observations.strip():
            raise ValueError("请至少输入访谈材料、量表信息或咨询师观察之一。")

        source_text = "\n".join([raw_text, scales, observations, context])
        high_risk_scan = scan_high_risk_keywords(source_text)

        if enable_redaction:
            raw_text = redact_pii(raw_text)
            scales = redact_pii(scales)
            observations = redact_pii(observations)
            context = redact_pii(context)

        material = build_material(raw_text, scales, observations, context)

        intake = self._call_json_agent(
            "intake_agent_output",
            INTAKE_PROMPT,
            material,
            INTAKE_SCHEMA,
        )

        risk_payload = json.dumps(
            {
                "raw_material": material,
                "intake_result": intake,
                "local_keyword_scan": high_risk_scan,
            },
            ensure_ascii=False,
        )
        risk = self._call_json_agent(
            "risk_agent_output",
            RISK_PROMPT,
            risk_payload,
            RISK_SCHEMA,
        )

        conceptualization_payload = json.dumps(
            {
                "raw_material": material,
                "intake_result": intake,
                "risk_result": risk,
            },
            ensure_ascii=False,
        )
        conceptualization = self._call_json_agent(
            "conceptualization_agent_output",
            CONCEPTUALIZATION_PROMPT,
            conceptualization_payload,
            CONCEPTUALIZATION_SCHEMA,
        )

        supervision_payload = json.dumps(
            {
                "intake_result": intake,
                "risk_result": risk,
                "conceptualization_result": conceptualization,
            },
            ensure_ascii=False,
        )
        supervision = self._call_json_agent(
            "supervision_agent_output",
            SUPERVISION_PROMPT,
            supervision_payload,
            SUPERVISION_SCHEMA,
        )

        document_payload = json.dumps(
            {
                "intake_result": intake,
                "risk_result": risk,
                "conceptualization_result": conceptualization,
                "supervision_result": supervision,
            },
            ensure_ascii=False,
        )
        documents = self._call_json_agent(
            "document_agent_output",
            DOCUMENT_PROMPT,
            document_payload,
            DOCUMENT_SCHEMA,
        )

        quality_payload = json.dumps(
            {
                "intake_result": intake,
                "risk_result": risk,
                "conceptualization_result": conceptualization,
                "supervision_result": supervision,
                "documents": documents,
            },
            ensure_ascii=False,
        )
        quality_review = self._call_json_agent(
            "quality_review_agent_output",
            QUALITY_REVIEW_PROMPT,
            quality_payload,
            QUALITY_REVIEW_SCHEMA,
        )

        return {
            "local_high_risk_keyword_scan": high_risk_scan,
            "intake": intake,
            "risk": risk,
            "conceptualization": conceptualization,
            "supervision": supervision,
            "documents": documents,
            "quality_review": quality_review,
        }


def _list_items(items: list[str]) -> str:
    if not items:
        return "暂无"
    return "\n".join([f"- {item}" for item in items])


def to_markdown_report(result: Dict[str, Any]) -> str:
    """把完整结果转换为 Markdown 报告，方便下载与复制。"""
    intake = result.get("intake", {})
    risk = result.get("risk", {})
    conceptualization = result.get("conceptualization", {})
    supervision = result.get("supervision", {})
    documents = result.get("documents", {})
    quality = result.get("quality_review", {})
    local_scan = result.get("local_high_risk_keyword_scan", {})

    self_psy = conceptualization.get("self_psychology", {})

    lines = [
        "# 心理咨询师临床材料整理与督导协作 Agent 报告",
        "",
        "> 说明：本报告只作为咨询师复核、督导准备和文档整理辅助，不构成自动诊断或治疗建议。",
        "",
        "## 一、本地高风险关键词扫描",
        "",
        f"- 命中关键词：{', '.join(local_scan.get('hit_keywords', [])) or '无'}",
        f"- 说明：{local_scan.get('note', '')}",
        "",
        "## 二、材料结构化整理",
        "",
        "### 个案摘要",
        intake.get("case_summary", "暂无"),
        "",
        "### 核心困扰",
        _list_items(intake.get("presenting_problems", [])),
        "",
        "### 时间线",
    ]

    for item in intake.get("timeline", []):
        lines.append(
            f"- **{item.get('time_anchor', '')}**：{item.get('event', '')}；临床意义：{item.get('clinical_meaning', '')}"
        )

    lines += [
        "",
        "### 症状表现线索",
    ]
    for item in intake.get("symptoms", []):
        lines.append(
            f"- **{item.get('domain', '')}**：{item.get('evidence', '')}；严重度提示：{item.get('severity_hint', '')}"
        )

    lines += [
        "",
        "### 危险因素、保护因素与未知信息",
        "",
        "**危险因素**",
        _list_items(intake.get("risk_and_protective_factors", {}).get("risk_factors", [])),
        "",
        "**保护因素**",
        _list_items(intake.get("risk_and_protective_factors", {}).get("protective_factors", [])),
        "",
        "**未知信息**",
        _list_items(intake.get("risk_and_protective_factors", {}).get("unknowns", [])),
        "",
        "### 关键原话证据",
    ]

    for item in intake.get("verbatim_evidence", []):
        lines.append(f"- “{item.get('quote', '')}”：支持 {item.get('supports', '')}")

    lines += [
        "",
        "## 三、风险评估提示",
        "",
        f"整体风险等级提示：**{risk.get('overall_risk_level', '暂无')}**",
        "",
    ]

    for item in risk.get("risk_items", []):
        lines += [
            f"### {item.get('area', '')}",
            f"- 等级提示：{item.get('level', '')}",
            f"- 证据：{item.get('evidence', '')}",
            f"- 行动建议：{item.get('action_suggestion', '')}",
            "- 进一步访谈问题：",
            _list_items(item.get("follow_up_questions", [])),
            "",
        ]

    lines += [
        "### 转介与协作考虑",
        risk.get("referral_consideration", "暂无"),
        "",
        "### 学校/机构关注建议",
        risk.get("school_or_institution_attention", "暂无"),
        "",
        "### 风险评估限制",
        risk.get("limits", "暂无"),
        "",
        "## 四、个案概念化",
        "",
        "### 简版概念化",
        conceptualization.get("case_formulation_short", "暂无"),
        "",
        "### 开会口语表达版",
        conceptualization.get("case_formulation_meeting_version", "暂无"),
        "",
        "### 精神动力学假设",
        _list_items(conceptualization.get("psychodynamic_hypotheses", [])),
        "",
        "### 自体心理学视角",
        f"- 镜映需要：{self_psy.get('mirroring_need', '暂无')}",
        f"- 理想化需要：{self_psy.get('idealizing_need', '暂无')}",
        f"- 孪生需要：{self_psy.get('twinship_need', '暂无')}",
        f"- 自体凝聚性：{self_psy.get('self_cohesion', '暂无')}",
        f"- 自恋脆弱：{self_psy.get('narcissistic_vulnerability', '暂无')}",
        f"- 自恋暴怒或退缩：{self_psy.get('rage_or_withdrawal', '暂无')}",
        f"- 边界：{self_psy.get('boundaries', '暂无')}",
        f"- 移情期待：{self_psy.get('transference_expectation', '暂无')}",
        "",
        "### 家庭系统假设",
        _list_items(conceptualization.get("family_system_hypotheses", [])),
        "",
        "### CBT/技能视角",
        _list_items(conceptualization.get("cbt_or_skills_angle", [])),
        "",
        "### 不确定与待验证信息",
        _list_items(conceptualization.get("uncertainties", [])),
        "",
        "## 五、督导与下一步咨询建议",
        "",
        "### 下一次咨询目标",
        _list_items(supervision.get("next_session_goals", [])),
        "",
        "### 咨询联盟策略",
        supervision.get("alliance_strategy", "暂无"),
        "",
        "### 具体干预建议",
    ]

    for item in supervision.get("interventions", []):
        lines += [
            f"#### {item.get('timing', '')}",
            f"- 示例话术：{item.get('wording_example', '')}",
            f"- 目的：{item.get('purpose', '')}",
            f"- 注意事项：{item.get('caution', '')}",
            "",
        ]

    lines += [
        "### 反移情提醒",
        _list_items(supervision.get("countertransference_alerts", [])),
        "",
        "### 暂时不要急于推进",
        _list_items(supervision.get("do_not_rush", [])),
        "",
        "### 协作计划",
        supervision.get("collaboration_plan", "暂无"),
        "",
        "## 六、多场景文档",
        "",
        "### 咨询师内部专业版",
        documents.get("internal_professional_version", "暂无"),
        "",
        "### 学校/机构汇报版",
        documents.get("school_report_version", "暂无"),
        "",
        "### 督导讨论版",
        documents.get("supervision_discussion_version", "暂无"),
        "",
        "### 家长沟通版",
        documents.get("parent_communication_version", "暂无"),
        "",
        "### 匿名案例教学版",
        documents.get("case_teaching_anonymous_version", "暂无"),
        "",
        "### 边界说明",
        documents.get("disclaimer", "暂无"),
        "",
        "## 七、质量复核",
        "",
        f"- 隐私检查：{quality.get('privacy_pass', '暂无')}",
        f"- 证据检查：{quality.get('evidence_pass', '暂无')}",
        f"- 风险检查：{quality.get('risk_pass', '暂无')}",
        f"- 语言检查：{quality.get('language_pass', '暂无')}",
        "",
        "### 可能缺失的信息",
        _list_items(quality.get("possible_missing_information", [])),
        "",
        "### 修订建议",
        _list_items(quality.get("revision_suggestions", [])),
        "",
    ]
    return "\n".join(lines)
