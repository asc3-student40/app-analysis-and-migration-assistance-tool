import pytest
from pydantic import ValidationError

from app.models.schema import AppCloudReadinessResponse, ArchitectureDoc, CloudReadinessSummary, RepoEvaluation, TechEvaluation


def test_architecture_doc_validation_accepts_valid_payload() -> None:
    payload = {
        "app_name": "ride-sharing-app",
        "overview": "Overview",
        "tech_stack_summary": ["FastAPI"],
        "functional_description": "Functions",
        "service_composition": ["API"],
        "interaction_patterns": ["HTTP"],
        "data_flow": ["Request -> API"],
        "architecture_summary": "Summary",
        "key_inferences": ["Inference"],
        "uncertainties": ["Unknown"],
        "mermaid_diagram": "flowchart LR\\nClient-->API",
    }

    doc = ArchitectureDoc.model_validate(payload)

    assert doc.app_name == "ride-sharing-app"


def test_tech_evaluation_validation_rejects_invalid_status() -> None:
    with pytest.raises(ValidationError):
        TechEvaluation(
            tech="Java",
            current_version="17",
            required_version="21",
            status="REWRITE_REQUIRED",
            recommendation="Upgrade",
        )


def test_app_cloud_readiness_response_validation_accepts_nested_summary() -> None:
    response = AppCloudReadinessResponse(
        app_name="ride-sharing-app",
        summary=CloudReadinessSummary(
            overall_status="UPGRADES_REQUIRED",
            summary="Needs upgrade.",
            blockers=[],
            upgrades_required=["api:Java"],
            modernization_recommendations=[],
        ),
        repos=[
            RepoEvaluation(
                repo_name="api",
                tech_evaluation=[
                    TechEvaluation(
                        tech="Java",
                        current_version="17",
                        required_version="21",
                        status="UPGRADE_REQUIRED",
                        recommendation="Upgrade Java",
                    )
                ],
            )
        ],
    )

    assert response.summary.overall_status == "UPGRADES_REQUIRED"
