"""
数据库 ORM 模型 — 精简版
"""
from datetime import datetime
from sqlalchemy import Column, BigInteger, String, Float, Text, DateTime, JSON, UniqueConstraint, Index, Integer, Boolean
from db.database import Base


class RawArticle(Base):
    __tablename__ = "raw_articles"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    source = Column(String(50), nullable=False)
    source_id = Column(String(255), nullable=False)
    url = Column(Text)
    title = Column(Text)
    content = Column(Text)
    author = Column(String(255))
    publish_time = Column(DateTime(timezone=True), nullable=False)
    fetch_time = Column(DateTime(timezone=True), default=datetime.now)
    content_hash = Column(String(64), nullable=False)

    __table_args__ = (
        UniqueConstraint("source", "source_id", name="uq_source_id"),
        Index("idx_raw_time", "publish_time"),
        Index("idx_raw_source", "source"),
    )


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    article_id = Column(BigInteger, nullable=False)
    sentiment = Column(String(20))
    sentiment_score = Column(Float)
    entities = Column(JSON)
    topics = Column(JSON)
    summary = Column(Text)
    analyzed_at = Column(DateTime(timezone=True), default=datetime.now)
    model_version = Column(String(50), default="deepseek-chat")

    # V2 多维情绪字段
    primary_emotion = Column(String(20))
    intensity = Column(Integer, default=1)
    domain = Column(String(30))
    is_hot = Column(Boolean, default=False)
    keywords = Column(JSON)
    summary_zh = Column(Text)

    __table_args__ = (
        Index("idx_analysis_sentiment", "sentiment"),
    )
