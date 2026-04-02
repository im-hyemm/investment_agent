"""보고서 렌더링 서비스."""

from __future__ import annotations

from src.schemas.report import ReportOutput


def render_report_markdown(report: ReportOutput) -> str:
    """ReportOutput을 보고서형 Markdown으로 렌더링한다.

    Args:
        report: 보고서 structured 출력.

    Returns:
        str: Markdown 문자열.
    """

    sections = [f"# {report.title}", "", "## Executive Summary", report.summary, ""]

    ordered_titles = [
        "회사 개요",
        "시장 및 산업 분석",
        "경쟁 구도 분석",
        "주요 리스크",
        "투자 판단",
        "추가 확인 필요 사항",
    ]
    section_map = {item.heading: item.body for item in report.sections}

    for heading in ordered_titles:
        sections.append(f"## {heading}")
        sections.append(section_map.get(heading, "정보가 충분하지 않습니다."))
        sections.append("")

    sections.append("## 결론")
    sections.append(report.conclusion)
    sections.append("")

    sections.append("## 출처")
    if report.source_appendix:
        for index, source in enumerate(report.source_appendix, start=1):
            location = f"p.{source.page}" if source.page is not None else "페이지 정보 없음"
            url = f" ({source.url})" if source.url else ""
            sections.append(
                f"{index}. [{source.source_type}] {source.title} - {location}{url} | {source.snippet}"
            )
    else:
        sections.append("- 출처 정보가 없습니다.")

    return "\n".join(sections).strip() + "\n"
