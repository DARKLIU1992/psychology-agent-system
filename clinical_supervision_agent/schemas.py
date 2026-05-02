"""
各子 Agent 的结构化输出 JSON Schema。
这些 Schema 用于尽量稳定模型输出，方便前端展示与后续程序处理。
"""

from __future__ import annotations

INTAKE_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "case_summary": {"type": "string"},
        "presenting_problems": {"type": "array", "items": {"type": "string"}},
        "timeline": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "time_anchor": {"type": "string"},
                    "event": {"type": "string"},
                    "clinical_meaning": {"type": "string"},
                },
                "required": ["time_anchor", "event", "clinical_meaning"],
            },
        },
        "symptoms": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "domain": {"type": "string"},
                    "evidence": {"type": "string"},
                    "severity_hint": {"type": "string"},
                },
                "required": ["domain", "evidence", "severity_hint"],
            },
        },
        "relationship_context": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "family": {"type": "array", "items": {"type": "string"}},
                "peer": {"type": "array", "items": {"type": "string"}},
                "school_or_work": {"type": "array", "items": {"type": "string"}},
                "therapeutic_relationship": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["family", "peer", "school_or_work", "therapeutic_relationship"],
        },
        "risk_and_protective_factors": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "risk_factors": {"type": "array", "items": {"type": "string"}},
                "protective_factors": {"type": "array", "items": {"type": "string"}},
                "unknowns": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["risk_factors", "protective_factors", "unknowns"],
        },
        "verbatim_evidence": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "quote": {"type": "string"},
                    "supports": {"type": "string"},
                },
                "required": ["quote", "supports"],
            },
        },
        "privacy_notes": {"type": "array", "items": {"type": "string"}},
    },
    "required": [
        "case_summary",
        "presenting_problems",
        "timeline",
        "symptoms",
        "relationship_context",
        "risk_and_protective_factors",
        "verbatim_evidence",
        "privacy_notes",
    ],
}


RISK_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "overall_risk_level": {
            "type": "string",
            "enum": ["低", "中", "高", "信息不足，需要进一步评估"],
        },
        "risk_items": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "area": {"type": "string"},
                    "level": {"type": "string"},
                    "evidence": {"type": "string"},
                    "follow_up_questions": {"type": "array", "items": {"type": "string"}},
                    "action_suggestion": {"type": "string"},
                },
                "required": [
                    "area",
                    "level",
                    "evidence",
                    "follow_up_questions",
                    "action_suggestion",
                ],
            },
        },
        "referral_consideration": {"type": "string"},
        "school_or_institution_attention": {"type": "string"},
        "limits": {"type": "string"},
    },
    "required": [
        "overall_risk_level",
        "risk_items",
        "referral_consideration",
        "school_or_institution_attention",
        "limits",
    ],
}


CONCEPTUALIZATION_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "case_formulation_short": {"type": "string"},
        "case_formulation_meeting_version": {"type": "string"},
        "psychodynamic_hypotheses": {"type": "array", "items": {"type": "string"}},
        "self_psychology": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "mirroring_need": {"type": "string"},
                "idealizing_need": {"type": "string"},
                "twinship_need": {"type": "string"},
                "self_cohesion": {"type": "string"},
                "narcissistic_vulnerability": {"type": "string"},
                "rage_or_withdrawal": {"type": "string"},
                "boundaries": {"type": "string"},
                "transference_expectation": {"type": "string"},
            },
            "required": [
                "mirroring_need",
                "idealizing_need",
                "twinship_need",
                "self_cohesion",
                "narcissistic_vulnerability",
                "rage_or_withdrawal",
                "boundaries",
                "transference_expectation",
            ],
        },
        "family_system_hypotheses": {"type": "array", "items": {"type": "string"}},
        "cbt_or_skills_angle": {"type": "array", "items": {"type": "string"}},
        "uncertainties": {"type": "array", "items": {"type": "string"}},
    },
    "required": [
        "case_formulation_short",
        "case_formulation_meeting_version",
        "psychodynamic_hypotheses",
        "self_psychology",
        "family_system_hypotheses",
        "cbt_or_skills_angle",
        "uncertainties",
    ],
}


SUPERVISION_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "next_session_goals": {"type": "array", "items": {"type": "string"}},
        "alliance_strategy": {"type": "string"},
        "interventions": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "timing": {"type": "string"},
                    "wording_example": {"type": "string"},
                    "purpose": {"type": "string"},
                    "caution": {"type": "string"},
                },
                "required": ["timing", "wording_example", "purpose", "caution"],
            },
        },
        "countertransference_alerts": {"type": "array", "items": {"type": "string"}},
        "do_not_rush": {"type": "array", "items": {"type": "string"}},
        "collaboration_plan": {"type": "string"},
    },
    "required": [
        "next_session_goals",
        "alliance_strategy",
        "interventions",
        "countertransference_alerts",
        "do_not_rush",
        "collaboration_plan",
    ],
}


DOCUMENT_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "internal_professional_version": {"type": "string"},
        "school_report_version": {"type": "string"},
        "supervision_discussion_version": {"type": "string"},
        "parent_communication_version": {"type": "string"},
        "case_teaching_anonymous_version": {"type": "string"},
        "disclaimer": {"type": "string"},
    },
    "required": [
        "internal_professional_version",
        "school_report_version",
        "supervision_discussion_version",
        "parent_communication_version",
        "case_teaching_anonymous_version",
        "disclaimer",
    ],
}


QUALITY_REVIEW_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "privacy_pass": {"type": "string"},
        "evidence_pass": {"type": "string"},
        "risk_pass": {"type": "string"},
        "language_pass": {"type": "string"},
        "possible_missing_information": {"type": "array", "items": {"type": "string"}},
        "revision_suggestions": {"type": "array", "items": {"type": "string"}},
    },
    "required": [
        "privacy_pass",
        "evidence_pass",
        "risk_pass",
        "language_pass",
        "possible_missing_information",
        "revision_suggestions",
    ],
}
