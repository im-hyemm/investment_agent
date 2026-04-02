"""청킹 테스트."""

from src.retrieval.chunkers import ChunkRecord, ChunkingConfig, chunk_raw_blocks, dedupe_chunk_records
from src.retrieval.loaders import RawBlock


def test_chunker_preserves_metadata_and_types() -> None:
    """청킹 결과가 메타데이터를 유지하는지 확인한다."""

    blocks = [
        RawBlock(
            document_id="doc1",
            source_name="samsung_report.pdf",
            page_number=1,
            section_title="사업 개요",
            block_order=1,
            chunk_type="text",
            text="삼성전자는 반도체와 DX 사업을 운영하며 장기 성장 전략을 강조한다." * 5,
        ),
        RawBlock(
            document_id="doc1",
            source_name="samsung_report.pdf",
            page_number=2,
            section_title="재무 지표",
            block_order=2,
            chunk_type="table",
            text="[표 제목] 실적\n열: 사업부 | 매출\n행1: DS | 100\n행2: DX | 200",
        ),
    ]

    chunks = chunk_raw_blocks(
        raw_blocks=blocks,
        config=ChunkingConfig(
            chunk_size_text=120,
            chunk_size_table=120,
            chunk_overlap=20,
            min_chunk_length=20,
        ),
    )

    assert chunks
    assert any(chunk.chunk_type == "text" for chunk in chunks)
    assert any(chunk.chunk_type == "table" for chunk in chunks)
    assert all(chunk.source_name == "samsung_report.pdf" for chunk in chunks)


def test_dedupe_chunk_records_removes_exact_duplicates_and_reindexes() -> None:
    """정확히 같은 청크 텍스트를 제거하고 chunk_id를 재부여한다."""

    chunks = [
        ChunkRecord(
            document_id="doc1",
            source_name="samsung_report.pdf",
            page_number=1,
            section_title="사업 개요",
            chunk_type="text",
            block_order=1,
            chunk_id="chunk_000001",
            text="중복 텍스트",
        ),
        ChunkRecord(
            document_id="doc1",
            source_name="samsung_report.pdf",
            page_number=2,
            section_title="사업 개요",
            chunk_type="text",
            block_order=2,
            chunk_id="chunk_000002",
            text="중복 텍스트",
        ),
        ChunkRecord(
            document_id="doc1",
            source_name="samsung_report.pdf",
            page_number=3,
            section_title="재무 지표",
            chunk_type="table",
            block_order=3,
            chunk_id="chunk_000003",
            text="[표 제목] 실적\n열: 항목 | 값\n행1: 매출 | 100",
        ),
    ]

    deduped = dedupe_chunk_records(chunks)

    assert len(deduped) == 2
    assert [item.chunk_id for item in deduped] == ["chunk_000001", "chunk_000002"]
    assert deduped[0].text == "중복 텍스트"
    assert deduped[1].chunk_type == "table"
