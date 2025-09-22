from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.api.v1.modules.websiteAnalyzer.schemas import OTPRequest, OTPVerify, CrawlRequest, CrawlSummary, PaginatedCrawledUrls, AnalyzePageRequest, AnalyzePageSummary, PaginatedAnalyzedLinks
from app.api.v1.modules.websiteAnalyzer.service import OTPService, CrawlService, AnalyzeService

router = APIRouter()


@router.post("/send")
def send_otp(otp_request: OTPRequest, db: Session = Depends(get_db)):
    """Send OTP for various purposes"""
    return OTPService.send_otp(db, otp_request)


@router.post("/verify")
def verify_otp(otp_verify: OTPVerify, db: Session = Depends(get_db)):
    """Verify OTP for various purposes"""
    return OTPService.verify_otp(db, otp_verify)


@router.post("/resend")
def resend_otp(email: str, purpose: str, db: Session = Depends(get_db)):
    """Resend OTP"""
    return OTPService.resend_otp(db, email, purpose) 


@router.post("/crawl", response_model=CrawlSummary)
def crawl(req: CrawlRequest, db: Session = Depends(get_db)):
	"""Trigger a crawl for the provided start URL using Scrapy and store discovered URLs."""
	return CrawlService.run_crawl(db, req)


@router.get("/urls", response_model=PaginatedCrawledUrls)
def list_crawled_urls(
	root_url: str | None = Query(default=None),
	page: int = Query(default=1, ge=1),
	size: int = Query(default=20, ge=1, le=200),
	db: Session = Depends(get_db),
):
	"""List crawled URLs with optional root filter and pagination."""
	return CrawlService.list_urls(db, root_url, page, size)


@router.post("/analyze-page", response_model=AnalyzePageSummary)
def analyze_page(req: AnalyzePageRequest, db: Session = Depends(get_db)):
	"""Analyze a single webpage: extract all links and summarize each."""
	return AnalyzeService.analyze_page(db, req)


@router.get("/analyzed-urls", response_model=PaginatedAnalyzedLinks)
def list_analyzed_urls(
	page_url: str | None = Query(default=None),
	page: int = Query(default=1, ge=1),
	size: int = Query(default=20, ge=1, le=200),
	db: Session = Depends(get_db),
):
	"""List analyzed link summaries with optional page filter and pagination."""
	return AnalyzeService.list_analyzed(db, page_url, page, size)