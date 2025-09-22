from pydantic import BaseModel, EmailStr, AnyHttpUrl


class OTPRequest(BaseModel):
    email: EmailStr
    purpose: str  # "verification", "password_reset"


class OTPVerify(BaseModel):
    email: EmailStr
    otp: str
    purpose: str 


class CrawlRequest(BaseModel):
	start_url: AnyHttpUrl
	max_depth: int = 1
	max_pages: int = 100


class CrawlSummary(BaseModel):
	root_url: AnyHttpUrl
	total_discovered: int
	max_depth: int


class CrawledUrlItem(BaseModel):
	id: int
	root_url: str
	url: str
	title: str | None = None
	status: str | None = None
	depth: int | None = None


class PageMeta(BaseModel):
	page: int
	size: int
	total: int
	total_pages: int


class PaginatedCrawledUrls(BaseModel):
	items: list[CrawledUrlItem]
	meta: PageMeta


class AnalyzePageRequest(BaseModel):
	page_url: AnyHttpUrl
	include_external: bool = False
	max_links: int = 200


class AnalyzedLinkItem(BaseModel):
	id: int
	page_url: str
	url: str
	title: str | None = None
	status: str | None = None
	content_type: str | None = None
	content_length: int | None = None
	word_count: int | None = None


class AnalyzePageSummary(BaseModel):
	page_url: AnyHttpUrl
	links_found: int
	stored: int


class PaginatedAnalyzedLinks(BaseModel):
	items: list[AnalyzedLinkItem]
	meta: PageMeta