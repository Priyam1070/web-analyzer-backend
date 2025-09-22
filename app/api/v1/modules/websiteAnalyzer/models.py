from sqlalchemy import Column, Integer, String, DateTime, Text, JSON, ForeignKey
from sqlalchemy.sql import func
from app.db.base import Base


class ApplicationUrl(Base):
    __tablename__ = "application_url"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("registration.id", ondelete="CASCADE"), nullable=False)
    main_url = Column(String(200), nullable=True)
    url_list = Column(JSON, nullable=True)
    url_summary = Column(JSON, nullable=True)
    list_summary = Column(JSON, nullable=True)
    status = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class CrawledUrl(Base):
    __tablename__ = "crawled_urls"

    id = Column(Integer, primary_key=True, index=True)
    root_url = Column(Text, index=True, nullable=False)
    url = Column(Text, index=True, nullable=False)
    title = Column(Text, nullable=True)
    status = Column(String, nullable=True)
    depth = Column(Integer, nullable=True)
    discovered_at = Column(DateTime(timezone=True), server_default=func.now())


class AnalyzedLink(Base):
    __tablename__ = "analyzed_links"

    id = Column(Integer, primary_key=True, index=True)
    page_url = Column(Text, index=True, nullable=False)
    url = Column(Text, index=True, nullable=False)
    title = Column(Text, nullable=True)
    status = Column(String, nullable=True)
    content_type = Column(String, nullable=True)
    content_length = Column(Integer, nullable=True)
    word_count = Column(Integer, nullable=True)
    analyzed_at = Column(DateTime(timezone=True), server_default=func.now())


