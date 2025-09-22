from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.api.v1.modules.auth.models import User
from app.api.v1.modules.websiteAnalyzer.schemas import OTPRequest, OTPVerify, CrawlRequest, CrawlSummary, PaginatedCrawledUrls, CrawledUrlItem, PageMeta, AnalyzePageRequest, AnalyzePageSummary, PaginatedAnalyzedLinks, AnalyzedLinkItem
from app.utils.otp import generate_otp, store_otp, verify_otp, delete_otp
from app.services.email_service import EmailService
from app.api.v1.modules.websiteAnalyzer.models import CrawledUrl, AnalyzedLink
from urllib.parse import urlparse
import typing as t

# Scrapy imports are optional at runtime to avoid import cost when not crawling
try:
	from scrapy.crawler import CrawlerProcess
	import scrapy  # type: ignore
except Exception:  # pragma: no cover
	CrawlerProcess = t.cast(t.Any, None)
	scrapy = t.cast(t.Any, None)


class OTPService:
    
    @staticmethod
    def send_otp(db: Session, otp_request: OTPRequest) -> dict:
        """Send OTP for various purposes"""
        # Validate purpose
        valid_purposes = ["verification", "password_reset"]
        if otp_request.purpose not in valid_purposes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid purpose. Must be 'verification' or 'password_reset'"
            )
        
        # Check if user exists for verification
        if otp_request.purpose == "verification":
            user = db.query(User).filter(User.email == otp_request.email).first()
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found"
                )
            
            if user.is_verified:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Email already verified"
                )
        
        # Generate and store OTP
        otp = generate_otp()
        if not store_otp(otp_request.email, otp, otp_request.purpose):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to generate OTP"
            )
        
        # Send OTP email
        if not EmailService.send_otp_email(otp_request.email, otp, otp_request.purpose):
            # Delete OTP if email sending fails
            delete_otp(otp_request.email, otp_request.purpose)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to send OTP email"
            )
        
        return {
            "message": f"OTP sent to {otp_request.email}",
            "purpose": otp_request.purpose
        }
    
    @staticmethod
    def verify_otp(db: Session, otp_verify: OTPVerify) -> dict:
        """Verify OTP for various purposes"""
        # Validate purpose
        valid_purposes = ["verification", "password_reset"]
        if otp_verify.purpose not in valid_purposes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid purpose. Must be 'verification' or 'password_reset'"
            )
        
        # Verify OTP
        if not verify_otp(otp_verify.email, otp_verify.otp, otp_verify.purpose):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired OTP"
            )
        
        # Handle verification purpose
        if otp_verify.purpose == "verification":
            user = db.query(User).filter(User.email == otp_verify.email).first()
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found"
                )
            
            if user.is_verified:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Email already verified"
                )
            
            # Mark user as verified
            user.is_verified = True
            user.verification_token = None
            user.verification_token_expires = None
            db.commit()
        
        return {
            "message": "OTP verified successfully",
            "purpose": otp_verify.purpose
        }
    
    @staticmethod
    def resend_otp(db: Session, email: str, purpose: str) -> dict:
        """Resend OTP"""
        # Validate purpose
        valid_purposes = ["verification", "password_reset"]
        if purpose not in valid_purposes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid purpose. Must be 'verification' or 'password_reset'"
            )
        
        # Check if user exists for verification
        if purpose == "verification":
            user = db.query(User).filter(User.email == email).first()
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found"
                )
            
            if user.is_verified:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Email already verified"
                )
        
        # Delete existing OTP
        delete_otp(email, purpose)
        
        # Generate and store new OTP
        otp = generate_otp()
        if not store_otp(email, otp, purpose):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to generate OTP"
            )
        
        # Send new OTP email
        if not EmailService.send_otp_email(email, otp, purpose):
            # Delete OTP if email sending fails
            delete_otp(email, purpose)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to send OTP email"
            )
        
        return {
            "message": f"New OTP sent to {email}",
            "purpose": purpose
        } 


# -----------------------------
# Website crawling (Scrapy)
# -----------------------------

if CrawlerProcess is not None and scrapy is not None:

	class SimpleSpider(scrapy.Spider):  # type: ignore
		name = "simple_spider"
		custom_settings = {
			"LOG_ENABLED": False,
		}

		def __init__(self, start_url: str, max_depth: int, max_pages: int, root_netloc: str, db_session: Session, *args, **kwargs):
			super().__init__(*args, **kwargs)
			self.start_urls = [start_url]
			self.max_depth = max_depth
			self.max_pages = max_pages
			self.pages_seen = 0
			self.root_netloc = root_netloc
			self.db = db_session

		def parse(self, response):  # type: ignore
			if self.pages_seen >= self.max_pages:
				return
			self.pages_seen += 1
			title = response.xpath('//title/text()').get()
			depth = int(response.meta.get("depth", 0))
			self.db.add(CrawledUrl(root_url=self.start_urls[0], url=response.url, title=title, status=str(response.status), depth=depth))
			self.db.commit()

			if depth >= self.max_depth:
				return
			for href in response.css('a::attr(href)').getall():
				url = response.urljoin(href)
				if urlparse(url).netloc == self.root_netloc:
					yield response.follow(url, callback=self.parse)


class CrawlService:
	@staticmethod
	def run_crawl(db: Session, req: CrawlRequest) -> CrawlSummary:
		if CrawlerProcess is None:
			raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Scrapy is not available")
		root = str(req.start_url)
		root_netloc = urlparse(root).netloc
		process = CrawlerProcess(settings={"LOG_ENABLED": False, "DEPTH_PRIORITY": 1, "DEPTH_LIMIT": req.max_depth})
		process.crawl(SimpleSpider, start_url=root, max_depth=req.max_depth, max_pages=req.max_pages, root_netloc=root_netloc, db_session=db)
		process.start()
		count = db.query(CrawledUrl).filter(CrawledUrl.root_url == root).count()
		return CrawlSummary(root_url=root, total_discovered=count, max_depth=req.max_depth)

	@staticmethod
	def list_urls(db: Session, root_url: str | None, page: int, size: int) -> PaginatedCrawledUrls:
		query = db.query(CrawledUrl)
		if root_url:
			query = query.filter(CrawledUrl.root_url == root_url)
		total = query.count()
		page = max(1, page)
		size = max(1, min(size, 200))
		items = (
			query.order_by(CrawledUrl.id.desc())
			.offset((page - 1) * size)
			.limit(size)
			.all()
		)
		return PaginatedCrawledUrls(
			items=[
				CrawledUrlItem(
					id=i.id,
					root_url=i.root_url,
					url=i.url,
					title=i.title,
					status=i.status,
					depth=i.depth,
				)
				for i in items
			],
			meta=PageMeta(
				page=page,
				size=size,
				total=total,
				total_pages=(total + size - 1) // size,
			),
		)


class AnalyzeService:
	@staticmethod
	def analyze_page(db: Session, req: AnalyzePageRequest) -> AnalyzePageSummary:
		# Check if URL already analyzed
		root = str(req.page_url)
		existing_analysis = db.query(AnalyzedLink).filter(AnalyzedLink.page_url == root).first()
		if existing_analysis:
			# Count existing analyzed links for this page
			existing_count = db.query(AnalyzedLink).filter(AnalyzedLink.page_url == root).count()
			raise HTTPException(
				status_code=status.HTTP_409_CONFLICT,
				detail={
					"message": f"URL '{root}' is already analyzed in database",
					"existing_links_count": existing_count,
					"analyzed_at": existing_analysis.created_at.isoformat() if hasattr(existing_analysis, 'created_at') else None
				}
			)
		
		# Fetch the page, extract links, summarize each
		import requests
		from bs4 import BeautifulSoup
		from urllib.parse import urljoin, urlparse
		resp = requests.get(root, timeout=15)
		soup = BeautifulSoup(resp.text, 'html.parser')
		anchors = soup.find_all('a', href=True)
		links: list[str] = []
		root_netloc = urlparse(root).netloc
		for a in anchors:
			href = a['href']
			url = urljoin(root, href)
			if not req.include_external and urlparse(url).netloc != root_netloc:
				continue
			links.append(url)
		links = list(dict.fromkeys(links))[: max(1, req.max_links)]
		stored = 0
		for url in links:
			try:
				r = requests.get(url, timeout=15)
				ct = r.headers.get('Content-Type')
				cl = r.headers.get('Content-Length')
				title = None
				wc = None
				if 'text/html' in (ct or ''):
					hsoup = BeautifulSoup(r.text, 'html.parser')
					t = hsoup.find('title')
					title = t.text.strip() if t and t.text else None
					wc = len(hsoup.get_text(" ").split())
				al = AnalyzedLink(
					page_url=root,
					url=url,
					title=title,
					status=str(r.status_code),
					content_type=ct,
					content_length=int(cl) if (cl and cl.isdigit()) else None,
					word_count=wc,
				)
				db.add(al)
				stored += 1
			except Exception:
				continue
		db.commit()
		return AnalyzePageSummary(page_url=root, links_found=len(links), stored=stored)

	@staticmethod
	def list_analyzed(db: Session, page_url: str | None, page: int, size: int) -> PaginatedAnalyzedLinks:
		query = db.query(AnalyzedLink)
		if page_url:
			query = query.filter(AnalyzedLink.page_url == page_url)
		total = query.count()
		page = max(1, page)
		size = max(1, min(size, 200))
		rows = query.order_by(AnalyzedLink.id.desc()).offset((page-1)*size).limit(size).all()
		return PaginatedAnalyzedLinks(
			items=[
				AnalyzedLinkItem(
					id=r.id,
					page_url=r.page_url,
					url=r.url,
					title=r.title,
					status=r.status,
					content_type=r.content_type,
					content_length=r.content_length,
					word_count=r.word_count,
				)
				for r in rows
			],
			meta=PageMeta(page=page, size=size, total=total, total_pages=(total + size - 1)//size),
		)