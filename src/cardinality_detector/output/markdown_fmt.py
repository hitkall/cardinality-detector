"""Markdown output formatter."""

from __future__ import annotations

from cardinality_detector.models.analysis import AnalysisResult


def format_markdown(result: AnalysisResult) -> str:
    """Format analysis result as Markdown."""
    lines: list[str] = []

    # Header
    score = result.health_score
    lines.append(f"# Cardinality Analysis: {result.backend_name}")
    lines.append("")
    lines.append(f"**Backend:** {result.backend_type} @ {result.backend_url}")
    lines.append(f"**Analyzed:** {result.analyzed_at.strftime('%Y-%m-%d %H:%M:%S UTC')}")
    lines.append("")

    # Health Score
    lines.append(f"## Health Score: {score.score:.0f}/100 (Grade {score.grade.value})")
    lines.append("")
    lines.append(f"> {score.summary}")
    lines.append("")

    # Deductions
    if score.deductions:
        lines.append("### Score Deductions")
        lines.append("")
        lines.append("| Reason | Points | Detail |")
        lines.append("|--------|--------|--------|")
        for d in score.deductions:
            lines.append(f"| {d.reason} | -{d.points:.0f} | {d.detail} |")
        lines.append("")

    # Bonuses
    if score.bonuses:
        lines.append("### Score Bonuses")
        lines.append("")
        lines.append("| Reason | Points | Detail |")
        lines.append("|--------|--------|--------|")
        for b in score.bonuses:
            lines.append(f"| {b.reason} | +{b.points:.0f} | {b.detail} |")
        lines.append("")

    # Summary stats
    lines.append("## Summary")
    lines.append("")
    lines.append(f"- **Total Metrics:** {result.total_metrics:,}")
    lines.append(f"- **Total Series:** {result.total_series:,}")
    lines.append(f"- **Cardinality Exploders:** {len(result.exploders)}")
    lines.append(f"- **Unused Metrics:** {len(result.unused_metrics)}")
    lines.append("")

    # Exploders table
    if result.exploders:
        lines.append("## Cardinality Exploders")
        lines.append("")
        lines.append("| Metric | Series Count | Primary Label | Recommendation |")
        lines.append("|--------|-------------|---------------|----------------|")
        for e in result.exploders:
            label = e.primary_exploding_label or "N/A"
            rec = e.recommendation[:80] + "..." if len(e.recommendation) > 80 else e.recommendation
            lines.append(
                f"| `{e.metric.name}` | {e.metric.series_count:,} | {label} | {rec} |"
            )
        lines.append("")

    # Unused metrics
    if result.unused_metrics:
        lines.append("## Unused Metrics")
        lines.append("")
        for m in result.unused_metrics[:20]:
            lines.append(f"- `{m.name}`")
        if len(result.unused_metrics) > 20:
            lines.append(f"- ... and {len(result.unused_metrics) - 20} more")
        lines.append("")

    # Coverage
    cov = result.coverage
    lines.append("## Observability Coverage")
    lines.append("")
    lines.append(f"- **RED Method Coverage:** {cov.red_coverage_pct:.0f}%")
    lines.append(f"- **USE Method Coverage:** {cov.use_coverage_pct:.0f}%")
    lines.append(f"- **Recording Rules:** {'Yes' if cov.has_recording_rules else 'No'}")
    lines.append("")

    # Growth
    growth = result.growth
    if growth.total_series_now > 0:
        lines.append("## Growth")
        lines.append("")
        lines.append(f"- **Current Series:** {growth.total_series_now:,}")
        if growth.total_series_24h_ago is not None:
            lines.append(f"- **24h Ago:** {growth.total_series_24h_ago:,}")
        if growth.growth_rate_per_hour is not None:
            lines.append(f"- **Growth Rate:** {growth.growth_rate_per_hour:.1f} series/hour")
        lines.append("")

    # Recommendations
    if result.recommendations:
        lines.append("## Recommendations")
        lines.append("")
        for r in result.recommendations:
            icon = {"critical": "🔴", "warning": "🟡", "info": "🔵"}.get(r.severity.value, "")
            lines.append(f"### {icon} {r.title}")
            lines.append("")
            lines.append(r.description)
            if r.estimated_series_savings:
                lines.append(f"\n*Estimated savings: ~{r.estimated_series_savings:,} series*")
            lines.append("")

    return "\n".join(lines)
