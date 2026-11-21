"""Tests for Prometheus alerts/metrics exposition and pgvector halfvec(2048) migration."""
from pathlib import Path

import yaml

from app.core.database import Base, SessionLocal, engine
from app.monitoring.prometheus import exposition


def test_prometheus_alerts_yaml_valid():
    alerts_path = Path(__file__).resolve().parents[2] / "infrastructure" / "monitoring" / "alerts.yml"
    assert alerts_path.exists()
    data = yaml.safe_load(alerts_path.read_text(encoding="utf-8"))
    names = {rule["alert"] for grp in data["groups"] for rule in grp["rules"]}
    expected = {
        "FinanceAITargetDown",
        "FinanceAIDatabaseDown",
        "FinanceAIHigh5xxErrorRate",
        "FinanceAIHighP95Latency",
        "FinanceAICircuitBreakerOpen",
        "FinanceAIOutboxQueueBacklog",
        "FinanceAIBackupFailed",
        "FinanceAIBackupOverdue",
        "FinanceAIAuthFailureSpike",
        "FinanceAIRateLimitSurge",
    }
    assert expected.issubset(names)
    raw_yaml = alerts_path.read_text(encoding="utf-8")
    assert "financeai_backup_last_exit_code" in raw_yaml
    assert "financeai_backup_last_success_timestamp_seconds" in raw_yaml


def test_prometheus_exposition_includes_db_pool_and_up():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        out = exposition(db)
    finally:
        db.close()
    assert "financeai_db_up 1.0" in out
    assert "financeai_db_pool_checked_out" in out


def test_halfvec_hnsw_migration_present():
    mig = Path(__file__).resolve().parents[1] / "migrations" / "versions" / "011_halfvec_hnsw_index.sql"
    assert mig.exists()
    sql = mig.read_text(encoding="utf-8")
    assert "idx_chunks_embedding_halfvec_hnsw" in sql
    assert "halfvec(2048)" in sql
    assert "halfvec_cosine_ops" in sql
