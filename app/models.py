"""SQLAlchemy models mirroring docs/architecture.md §9."""
import uuid
from datetime import datetime

from sqlalchemy import Column, String, Float, Integer, DateTime, ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class OHLCV(Base):
    __tablename__ = "ohlcv"

    symbol = Column(String, primary_key=True)
    ts = Column(DateTime(timezone=True), primary_key=True)
    open = Column(Float)
    high = Column(Float)
    low = Column(Float)
    close = Column(Float)
    volume = Column(Integer)


class Features(Base):
    __tablename__ = "features"

    symbol = Column(String, primary_key=True)
    ts = Column(DateTime(timezone=True), primary_key=True)
    ema_20 = Column(Float)
    ema_50 = Column(Float)
    rsi_14 = Column(Float)
    atr_14 = Column(Float)
    adx_14 = Column(Float)
    bb_upper = Column(Float)
    bb_lower = Column(Float)
    realized_vol_20d = Column(Float)
    rolling_sharpe_60d = Column(Float)


class RegimeLabel(Base):
    __tablename__ = "regime_labels"

    symbol = Column(String, primary_key=True)
    ts = Column(DateTime(timezone=True), primary_key=True)
    regime = Column(String, nullable=False)  # bull | bear | sideways | high_vol | low_vol
    hmm_confidence = Column(Float)
    gmm_confidence = Column(Float)
    ensemble_confidence = Column(Float)


class Strategy(Base):
    __tablename__ = "strategies"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    rule_definition = Column(JSON, nullable=False)  # entry/exit conditions
    strategy_type = Column(String, nullable=False)  # momentum | mean_reversion | breakout
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)


class BacktestResult(Base):
    __tablename__ = "backtest_results"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    strategy_id = Column(UUID(as_uuid=True), ForeignKey("strategies.id"))
    symbol = Column(String, nullable=False)
    regime = Column(String)
    sharpe = Column(Float)
    sortino = Column(Float)
    max_drawdown = Column(Float)
    total_return = Column(Float)
    win_rate = Column(Float)
    trade_count = Column(Integer)
    data_snapshot_id = Column(String, nullable=False)  # reproducibility
    run_at = Column(DateTime(timezone=True), default=datetime.utcnow)
