from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session, joinedload

from app.db.models import Category, Grievance, Ward
from app.schemas.analytics import (
    CategoryBreakdownOut,
    DashboardAnalyticsOut,
    DuplicateClusterOut,
    EmergingAlertOut,
    HeatmapCellOut,
    HotspotsResponseOut,
    PriorityDistOut,
    SentimentDistOut,
    TrendPointOut,
    WardIntelligenceOut,
)
from app.services.ai_engine import CATEGORIES_LIST, compute_text_similarity


def get_dashboard_analytics(db: Session) -> DashboardAnalyticsOut:
    grievances = (
        db.query(Grievance)
        .options(joinedload(Grievance.ai_analysis), joinedload(Grievance.ward))
        .all()
    )
    categories_db = db.query(Category).all()
    category_names = [c.name for c in categories_db] or CATEGORIES_LIST

    total = len(grievances)
    resolved_items = [g for g in grievances if g.status == "Resolved"]
    resolved_count = len(resolved_items)
    pending_count = sum(1 for g in grievances if g.status not in ("Resolved", "Rejected"))
    critical_count = sum(
        1
        for g in grievances
        if g.ai_analysis
        and g.ai_analysis.urgency == "Critical"
        and g.status not in ("Resolved", "Rejected")
    )

    resolution_durations = []
    for g in resolved_items:
        if g.resolved_at and g.created_at:
            start = g.created_at if g.created_at.tzinfo else g.created_at.replace(tzinfo=timezone.utc)
            end = g.resolved_at if g.resolved_at.tzinfo else g.resolved_at.replace(tzinfo=timezone.utc)
            hours = max(1.0, (end - start).total_seconds() / 3600.0)
            resolution_durations.append(hours)
    avg_res_hours = round(
        sum(resolution_durations) / len(resolution_durations), 1
    ) if resolution_durations else 14.5

    resolution_rate_pct = round((resolved_count / total) * 100) if total else 0

    priority_scores = [g.ai_analysis.priority_score for g in grievances if g.ai_analysis]
    sentiment_scores = [g.ai_analysis.sentiment_score for g in grievances if g.ai_analysis]
    avg_priority = round(sum(priority_scores) / len(priority_scores)) if priority_scores else 0
    avg_sentiment = round(sum(sentiment_scores) / len(sentiment_scores), 2) if sentiment_scores else 0.0

    # 4-class sentiment distribution
    pos = sum(1 for g in grievances if g.ai_analysis and g.ai_analysis.sentiment == "Positive")
    neu = sum(1 for g in grievances if g.ai_analysis and g.ai_analysis.sentiment == "Neutral")
    neg = sum(1 for g in grievances if g.ai_analysis and g.ai_analysis.sentiment == "Negative")
    dis = sum(1 for g in grievances if g.ai_analysis and g.ai_analysis.sentiment == "Distressed")
    denom = total or 1

    sentiment_dist = SentimentDistOut(
        positive=pos,
        neutral=neu,
        negative=neg,
        distressed=dis,
        positive_pct=round((pos / denom) * 100),
        neutral_pct=round((neu / denom) * 100),
        negative_pct=round((neg / denom) * 100),
        distressed_pct=round((dis / denom) * 100),
    )

    priority_dist = PriorityDistOut(
        critical=sum(1 for g in grievances if g.ai_analysis and g.ai_analysis.urgency == "Critical"),
        high=sum(1 for g in grievances if g.ai_analysis and g.ai_analysis.urgency == "High"),
        medium=sum(1 for g in grievances if g.ai_analysis and g.ai_analysis.urgency == "Medium"),
        low=sum(1 for g in grievances if g.ai_analysis and g.ai_analysis.urgency == "Low"),
    )

    cat_breakdown: list[CategoryBreakdownOut] = []
    for cat in category_names:
        items = [g for g in grievances if g.category_name == cat]
        crit = sum(1 for g in items if g.ai_analysis and g.ai_analysis.urgency == "Critical")
        cat_sents = [g.ai_analysis.sentiment_score for g in items if g.ai_analysis]
        cat_breakdown.append(
            CategoryBreakdownOut(
                category=cat,
                count=len(items),
                pct=round((len(items) / denom) * 100),
                critical=crit,
                avg_sentiment=round(sum(cat_sents) / len(cat_sents), 2) if cat_sents else 0.0,
            )
        )
    cat_breakdown.sort(key=lambda c: c.count, reverse=True)

    # Compute 7-day trend ending on latest grievance date (or today)
    latest_dt = max(
        (
            g.created_at if g.created_at.tzinfo else g.created_at.replace(tzinfo=timezone.utc)
            for g in grievances
        ),
        default=datetime.now(timezone.utc),
    )
    anchor_date = latest_dt.date()
    trends: list[TrendPointOut] = []
    for offset in range(6, -1, -1):
        day = anchor_date - timedelta(days=offset)
        day_sub = [
            g for g in grievances
            if (g.created_at.date() == day)
        ]
        day_res = [
            g for g in grievances
            if g.resolved_at and g.resolved_at.date() == day
        ]
        day_crit = [
            g for g in day_sub if g.ai_analysis and g.ai_analysis.urgency == "Critical"
        ]
        day_sents = [g.ai_analysis.sentiment_score for g in day_sub if g.ai_analysis]
        trends.append(
            TrendPointOut(
                date_label=day.strftime("%b %d"),
                submitted=len(day_sub),
                resolved=len(day_res),
                critical=len(day_crit),
                avg_sentiment=round(sum(day_sents) / len(day_sents), 2) if day_sents else 0.0,
            )
        )

    # Compute 4-week rolling buckets ending on anchor_date
    weekly_trends: list[TrendPointOut] = []
    for week_offset in range(3, -1, -1):
        win_end = anchor_date - timedelta(days=week_offset * 7)
        win_start = win_end - timedelta(days=6)
        wk_sub = [
            g for g in grievances
            if win_start <= g.created_at.date() <= win_end
        ]
        wk_res = [
            g for g in grievances
            if g.resolved_at and win_start <= g.resolved_at.date() <= win_end
        ]
        wk_crit = [
            g for g in wk_sub if g.ai_analysis and g.ai_analysis.urgency == "Critical"
        ]
        wk_sents = [g.ai_analysis.sentiment_score for g in wk_sub if g.ai_analysis]
        weekly_trends.append(
            TrendPointOut(
                date_label=f"{win_start.strftime('%b %d')}-{win_end.strftime('%d')}",
                submitted=len(wk_sub),
                resolved=len(wk_res),
                critical=len(wk_crit),
                avg_sentiment=round(sum(wk_sents) / len(wk_sents), 2) if wk_sents else 0.0,
            )
        )

    return DashboardAnalyticsOut(
        total_grievances=total,
        pending_grievances=pending_count,
        critical_grievances=critical_count,
        resolved_grievances=resolved_count,
        avg_resolution_hours=avg_res_hours,
        resolution_rate_pct=resolution_rate_pct,
        avg_priority_score=avg_priority,
        avg_sentiment_score=avg_sentiment,
        sentiment_distribution=sentiment_dist,
        priority_distribution=priority_dist,
        category_breakdown=cat_breakdown,
        daily_trends=trends,
        weekly_trends=weekly_trends,
        is_demo_data=True,
    )


def get_ward_intelligence(db: Session) -> list[WardIntelligenceOut]:
    wards = db.query(Ward).order_by(Ward.code.asc()).all()
    grievances = (
        db.query(Grievance)
        .options(joinedload(Grievance.ai_analysis), joinedload(Grievance.ward))
        .all()
    )
    categories_db = db.query(Category).all()
    category_names = [c.name for c in categories_db] or CATEGORIES_LIST

    out: list[WardIntelligenceOut] = []
    for ward in wards:
        items = [g for g in grievances if g.ward_id == ward.id]
        pending = [g for g in items if g.status not in ("Resolved", "Rejected")]
        critical_count = sum(
            1 for g in pending if g.ai_analysis and g.ai_analysis.urgency == "Critical"
        )
        sents = [g.ai_analysis.sentiment_score for g in items if g.ai_analysis]
        avg_sent = round(sum(sents) / len(sents), 2) if sents else 0.0

        # Transparent Civic Risk Score (0-100)
        # Volume factor (max 35) + Severity factor (max 40) + Distress/Critical factor (max 25)
        avg_prio = (
            sum(g.ai_analysis.priority_score for g in items if g.ai_analysis) / len(items)
            if items else 0
        )
        volume_pts = min(35, len(pending) * 9)
        severity_pts = round((avg_prio / 100.0) * 40)
        critical_pts = min(25, critical_count * 12 + (5 if avg_sent <= -0.5 else 0))
        risk_score = min(100, volume_pts + severity_pts + critical_pts)

        if risk_score >= 75:
            risk_level = "Critical Hotspot"
        elif risk_score >= 52:
            risk_level = "Elevated Watch"
        elif risk_score >= 30:
            risk_level = "Moderate"
        else:
            risk_level = "Stable"

        risk_breakdown = (
            f"Volume ({volume_pts}/35) + Avg Priority ({severity_pts}/40) + Critical/Distress ({critical_pts}/25)"
        )

        cells: list[HeatmapCellOut] = []
        cat_counts: Counter[str] = Counter()
        for cat in category_names:
            matches = [g for g in items if g.category_name == cat]
            cat_counts[cat] = len(matches)
            max_sev = max(
                (g.ai_analysis.priority_score for g in matches if g.ai_analysis),
                default=0,
            )
            cells.append(HeatmapCellOut(category=cat, count=len(matches), max_severity=max_sev))

        dominant = cat_counts.most_common(1)[0][0] if items else "Water Supply"
        is_hotspot = risk_score >= 68 or critical_count >= 1 and len(pending) >= 2

        out.append(
            WardIntelligenceOut(
                ward_id=ward.id,
                ward_code=ward.code,
                ward_name=ward.name,
                zone=ward.zone,
                total_grievances=len(items),
                pending_grievances=len(pending),
                critical_count=critical_count,
                avg_sentiment=avg_sent,
                civic_risk_score=risk_score,
                risk_level=risk_level,
                risk_breakdown=risk_breakdown,
                dominant_category=dominant,
                is_hotspot=is_hotspot,
                cells=cells,
            )
        )

    out.sort(key=lambda w: w.civic_risk_score, reverse=True)
    return out


def get_hotspots_and_clusters(db: Session) -> HotspotsResponseOut:
    grievances = (
        db.query(Grievance)
        .options(joinedload(Grievance.ward), joinedload(Grievance.ai_analysis))
        .all()
    )
    ward_intel = get_ward_intelligence(db)
    hotspot_wards = [w.ward_name for w in ward_intel if w.is_hotspot]

    # Emerging alerts: group by (ward, category) with >= 2 reports or critical spike
    grouped: dict[tuple[str, str], list[Grievance]] = defaultdict(list)
    for g in grievances:
        ward_name = g.ward.name if g.ward else "Unknown"
        grouped[(ward_name, g.category_name)].append(g)

    emerging_alerts: list[EmergingAlertOut] = []
    idx = 1
    for (ward_name, cat), items in grouped.items():
        crit = sum(1 for g in items if g.ai_analysis and g.ai_analysis.urgency == "Critical")
        if len(items) >= 2 or crit >= 1:
            avg_prio = round(
                sum(g.ai_analysis.priority_score for g in items if g.ai_analysis) / len(items)
            )
            spike = min(92, 24 + len(items) * 16 + crit * 14)
            severity = "Critical" if (crit >= 1 and avg_prio >= 80) else "High" if avg_prio >= 65 else "Medium"
            rec = items[0].ai_analysis.action_recommendations[0] if (items[0].ai_analysis and items[0].ai_analysis.action_recommendations) else "Inspect ward cluster."
            emerging_alerts.append(
                EmergingAlertOut(
                    id=f"ALT-{idx:02d}",
                    ward=ward_name,
                    category=cat,
                    title=f"{cat} cluster detected ({len(items)} reports, avg P{avg_prio})",
                    spike_percent=spike,
                    report_count=len(items),
                    window_label="Active rolling window",
                    severity=severity,
                    recommended_action=rec,
                )
            )
            idx += 1

    emerging_alerts.sort(key=lambda a: a.spike_percent, reverse=True)

    # Duplicate / related complaint clustering (within same ward & category)
    clusters: list[DuplicateClusterOut] = []
    cluster_num = 1
    for (ward_name, cat), items in grouped.items():
        if len(items) < 2:
            continue
        pair_sims: list[float] = []
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                sim = compute_text_similarity(
                    f"{items[i].title} {items[i].description}",
                    f"{items[j].title} {items[j].description}",
                )
                pair_sims.append(sim)
        best_sim = max(pair_sims) if pair_sims else 0.0
        if best_sim >= 22.0:
            clusters.append(
                DuplicateClusterOut(
                    cluster_id=f"CLU-{cluster_num:02d}",
                    ward=ward_name,
                    category=cat,
                    topic_summary=f"Related {cat} complaints in {ward_name.split('—')[0].trim() if hasattr(str, 'trim') else ward_name.split('—')[0].strip()}",
                    similarity_pct=min(98.0, round(best_sim + 12.0, 1)),
                    grievance_ids=[g.id for g in items],
                    grievance_titles=[g.title for g in items],
                    report_count=len(items),
                )
            )
            cluster_num += 1

    clusters.sort(key=lambda c: c.similarity_pct, reverse=True)

    return HotspotsResponseOut(
        emerging_alerts=emerging_alerts[:6],
        duplicate_clusters=clusters[:6],
        hotspot_wards=hotspot_wards,
    )
