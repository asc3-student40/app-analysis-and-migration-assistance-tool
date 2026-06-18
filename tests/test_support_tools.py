from app.tools.support_tools import (
    check_tech_support,
    compare_versions,
    generate_recommendation,
    get_minimum_version,
    get_unsupported_reason,
)


POLICY = {
    "supported_tech": {
        "Java": {"min_version": "21"},
        "Spring Boot": {"min_version": "3.3"},
    },
    "unsupported_tech": {
        "Struts": {"reason": "Deprecated framework"},
    },
}


def test_check_tech_support_is_case_and_whitespace_insensitive() -> None:
    assert check_tech_support(POLICY, "  spring   boot ") == "supported"
    assert check_tech_support(POLICY, "struts") == "unsupported"
    assert check_tech_support(POLICY, "SomeNewToolX") == "unknown"


def test_get_minimum_version_handles_supported_and_missing_values() -> None:
    assert get_minimum_version(POLICY, "java") == "21"

    partial_policy = {
        "supported_tech": {
            "Python": {"min_version": "  "},
            "Go": "invalid-shape",
        }
    }
    assert get_minimum_version(partial_policy, "Python") is None
    assert get_minimum_version(partial_policy, "Go") is None


def test_get_unsupported_reason_handles_supported_unknown_and_missing_reason() -> None:
    assert get_unsupported_reason(POLICY, "Struts") == "Deprecated framework"
    assert get_unsupported_reason(POLICY, "Java") is None

    partial_policy = {"unsupported_tech": {"COBOL": {"reason": "   "}}}
    assert get_unsupported_reason(partial_policy, "COBOL") is None


def test_compare_versions_supports_padding_and_non_numeric_inputs() -> None:
    assert compare_versions("3.10", "3.3") == "pass"
    assert compare_versions("3.3", "3.3.1") == "fail"
    assert compare_versions("latest", "3.3") == "fail"


def test_generate_recommendation_variants() -> None:
    assert (
        generate_recommendation(
            {
                "status": "supported-pass",
                "tech_name": "Java",
                "queried_version": "21",
                "required_version": "21",
            }
        )
        == "✅ Supported: Java 21 is supported and ready for cloud migration"
    )

    assert (
        generate_recommendation(
            {
                "status": "supported-upgrade",
                "tech_name": "Java",
                "required_version": "21",
            }
        )
        == "⚠️ Upgrade Required: Upgrade Java to version 21 for cloud readiness"
    )

    assert (
        generate_recommendation(
            {
                "status": "unsupported",
                "tech_name": "Struts",
                "reason": "Deprecated framework",
            }
        )
        == "❌ Not Supported: Struts is not supported for cloud migration. Reason: Deprecated framework"
    )

    assert (
        generate_recommendation({"status": "anything-else", "tech_name": "X"})
        == "❓ Unknown: Technology not present in policy. Requires human analysis"
    )
