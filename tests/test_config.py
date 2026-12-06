from dataclasses import replace

from config import settings


def test_local_and_cloud_resource_limits_are_separate():
    local = replace(settings, deployment_mode="local")
    cloud = replace(settings, deployment_mode="cloud")
    assert local.max_upload_mb == local.local_max_upload_mb
    assert local.max_pdf_pages == local.local_max_pdf_pages
    assert cloud.max_upload_mb == cloud.cloud_max_upload_mb
    assert cloud.max_pdf_pages == cloud.cloud_max_pdf_pages
    assert local.max_documents == local.local_max_documents
    assert cloud.max_documents == cloud.cloud_max_documents
    assert cloud.max_session_bytes == cloud.cloud_max_session_mb * 1024 * 1024
    assert cloud.max_top_k == cloud.cloud_max_top_k
    assert cloud.max_context_chars == cloud.cloud_max_context_chars
    assert cloud.max_answer_tokens == cloud.cloud_max_answer_tokens
    assert cloud.max_question_batch == cloud.cloud_max_question_batch
    assert cloud.embedding_batch_limits == (cloud.cloud_embedding_chunks_batch, cloud.cloud_embedding_encode_batch)
    assert local.local_max_upload_mb == 100
    assert local.local_max_pdf_pages == 2000
    assert cloud.cloud_max_upload_mb == 10
    assert cloud.cloud_max_pdf_pages == 150


def test_cloud_documents_trigger_ram_preflight_at_cloud_thresholds(monkeypatch):
    from dataclasses import replace
    import rag.resources as resources
    cloud = replace(settings, deployment_mode="cloud")
    monkeypatch.setattr(resources, "settings", cloud)
    assert resources.is_large_document(1 * 1024 * 1024, 75)
    assert resources.is_large_document(5 * 1024 * 1024, 1)
    assert not resources.is_large_document(1024, 10)
