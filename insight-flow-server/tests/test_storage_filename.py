from uuid import UUID

from app.services.storage_service import build_storage_path, sanitize_storage_filename


def test_sanitize_strips_em_dash_and_spaces() -> None:
    original = (
        "Heritage Art Bazaar — Functional Specification & Workflow Documentation.pdf"
    )
    safe = sanitize_storage_filename(original)
    assert safe == (
        "Heritage_Art_Bazaar_Functional_Specification_Workflow_Documentation.pdf"
    )
    assert all(ord(ch) < 128 for ch in safe)


def test_sanitize_preserves_extension_for_non_ascii_stem() -> None:
    assert sanitize_storage_filename("报指南.pdf") == "file.pdf"
    assert sanitize_storage_filename("café résumé.csv") == "cafe_resume.csv"


def test_build_storage_path_uses_sanitized_name() -> None:
    user_id = UUID("94a50a38-d328-4a53-95cb-596e213967de")
    document_id = UUID("61ff880e-a842-407c-ae8f-cfa9162b8c10")
    path = build_storage_path(
        user_id,
        document_id,
        "Heritage Art Bazaar — Functional Specification & Workflow Documentation.pdf",
    )
    assert path == (
        "94a50a38-d328-4a53-95cb-596e213967de/"
        "61ff880e-a842-407c-ae8f-cfa9162b8c10/"
        "Heritage_Art_Bazaar_Functional_Specification_Workflow_Documentation.pdf"
    )
