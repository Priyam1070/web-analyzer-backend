from fastapi import FastAPI, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from bs4 import BeautifulSoup
from sqlalchemy.orm import sessionmaker
import requests
from .security import SECURITY_HEADERS, ALLOWED_ORIGINS, sanitize_input, validate_email
from .db.session import engine, SessionLocal
from .api.v1.modules.auth.models import User
from .api.v1.modules.websiteAnalyzer.models import ApplicationUrl
from .db.base import Base
from .api.v1.api_router import api_router

app = FastAPI(
    title="Website Analysis & Authentication System",
    description="Complete system with website analysis, user authentication, and OTP functionality",
    version="1.0.0"
)

# Create tables
Base.metadata.create_all(bind=engine)

# Include API routers
app.include_router(api_router, prefix="/api/v1")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

# Security headers middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    # Skip security headers for docs pages
    if not request.url.path.startswith(("/docs", "/redoc", "/openapi.json")):
        for header, value in SECURITY_HEADERS.items():
            response.headers[header] = value
    return response

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Referer": "https://www.google.com/"
}

def get_absolute_url(base_url, link):
    """Convert relative URLs to absolute URLs"""
    from urllib.parse import urljoin, urlparse
    if not link:
        return None
    if link.startswith(('http://', 'https://')):
        return link
    if link.startswith('//'):
        return f"https:{link}"
    return urljoin(base_url, link)

def generate_detailed_summary(content_data, full_text):
    """Generate comprehensive summary using AI or fallback method"""
    try:
        # Create detailed prompt for AI
        prompt = f"""Analyze this webpage and provide a comprehensive summary covering:
1. Main topic and purpose
2. Key information and data presented
3. Target audience
4. Important sections/categories
5. Notable features or functionality

Webpage Details:
Title: {content_data.get('title', 'N/A')}
Headings: {', '.join(content_data.get('headings', [])[:5])}
Meta Description: {content_data.get('meta_description', 'N/A')}

Content Preview:
{full_text}

Provide a detailed 4-5 sentence analysis:"""
        
        ollama_url = "http://localhost:11434/api/generate"
        payload = {
            "model": "llama3",
            "prompt": prompt,
            "stream": False
        }
        response = requests.post(ollama_url, json=payload, timeout=45)
        if response.status_code == 200:
            ai_response = response.json().get("response", "").strip()
            if ai_response:
                return ai_response
    except:
        pass
    
    # Fallback detailed summary
    title = content_data.get('title', 'Untitled Page')
    headings = content_data.get('headings', [])
    paragraphs = content_data.get('paragraphs', [])
    
    summary_parts = [f"This webpage titled '{title}' contains"]
    
    if headings:
        summary_parts.append(f"sections covering: {', '.join(headings[:3])}")
    
    if paragraphs:
        main_content = ' '.join(paragraphs[:2])[:200]
        summary_parts.append(f"The main content discusses: {main_content}...")
    
    summary_parts.append(f"The page has {content_data.get('images', 0)} images and {content_data.get('links_count', 0)} links.")
    
    return ' '.join(summary_parts)

def extract_detailed_content(soup):
    """Extract detailed content from webpage"""
    content = {
        'title': soup.title.string.strip() if soup.title else '',
        'headings': [h.get_text().strip() for h in soup.find_all(['h1', 'h2', 'h3'])[:10]],
        'paragraphs': [p.get_text().strip() for p in soup.find_all('p')[:8] if p.get_text().strip() and len(p.get_text().strip()) > 20],
        'meta_description': '',
        'images': len(soup.find_all('img')),
        'links_count': len(soup.find_all('a', href=True))
    }
    
    meta = soup.find('meta', attrs={'name': 'description'})
    if meta:
        content['meta_description'] = meta.get('content', '').strip()
    
    return content

def summarize_url(url):
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15, allow_redirects=True)
        resp.raise_for_status()
        
        if 'text/html' not in resp.headers.get('content-type', '').lower():
            return {'error': 'Not an HTML page', 'content_type': resp.headers.get('content-type', 'unknown')}
        
        soup = BeautifulSoup(resp.text, "html.parser")
        detailed_content = extract_detailed_content(soup)
        
        # Get main text content
        text = soup.get_text(separator=' ', strip=True)
        text_for_summary = text[:3000] if len(text) > 3000 else text
        
        # Generate detailed AI summary
        detailed_summary = generate_detailed_summary(detailed_content, text_for_summary)
        
        # Get text preview for display
        text_preview = text[:500] if len(text) > 500 else text
        
        return {
            'status': 'success',
            'url': url,
            'content': detailed_content,
            'text_preview': text_preview,
            'detailed_summary': detailed_summary,
            'word_count': len(text.split())
        }
        
    except requests.exceptions.Timeout:
        return {'error': 'Request timeout', 'url': url}
    except requests.exceptions.ConnectionError:
        return {'error': 'Connection failed', 'url': url}
    except requests.exceptions.HTTPError as e:
        return {'error': f'HTTP error: {e.response.status_code}', 'url': url}
    except Exception as e:
        return {'error': f'Unexpected error: {str(e)}', 'url': url}

@app.get("/test-db", tags=["Database"])
def test_database():
    """Test database connectivity and show stored data"""
    db = SessionLocal()
    try:
        # Test connection
        analyses = db.query(ApplicationUrl).limit(5).all()
        total_count = db.query(ApplicationUrl).count()
        
        sample_data = []
        for analysis in analyses:
            url_count = len(analysis.url_list) if analysis.url_list else 0
            sample_data.append({
                "id": analysis.id,
                "user_id": analysis.user_id,
                "url_count": url_count,
                "created_at": analysis.created_at.isoformat() if analysis.created_at else None
            })
        
        return {
            "database_status": "Connected",
            "total_analysis_sessions": total_count,
            "sample_data": sample_data
        }
    except Exception as e:
        return {"database_status": "Error", "error": str(e)}
    finally:
        db.close()

@app.get("/test-insert", tags=["Database"])
def test_insert():
    """Test inserting data into application_url table"""
    db = SessionLocal()
    try:
        # Ensure default user exists
        default_user = db.query(User).filter(User.id == 1).first()
        if not default_user:
            from app.core.security import get_password_hash
            import secrets
            default_user = User(
                name="Test User",
                email="test@example.com",
                password=get_password_hash("testpass123"),
                secret_key=secrets.token_urlsafe(32),
                auth_provider="system",
                status=1
            )
            db.add(default_user)
            db.commit()
            db.refresh(default_user)
        
        # Insert test data
        test_analysis = ApplicationUrl(
            user_id=default_user.id,
            main_url="https://example.com",
            url_list=["https://example.com", "https://test.com"],
            url_summary={"https://example.com": "Test summary 1", "https://test.com": "Test summary 2"},
            list_summary={"https://example.com": {"title": "Example", "status": "success"}, "https://test.com": {"title": "Test", "status": "success"}},
            status=1
        )
        db.add(test_analysis)
        db.commit()
        db.refresh(test_analysis)
        
        return {
            "status": "success",
            "message": "Test data inserted successfully",
            "analysis_id": test_analysis.id,
            "user_id": test_analysis.user_id
        }
    except Exception as e:
        db.rollback()
        import traceback
        return {
            "status": "error",
            "error": str(e),
            "traceback": traceback.format_exc()
        }
    finally:
        db.close()

@app.get("/analyze", tags=["Website Analysis"])
def analyze(url: str = Query(..., description="Website URL to analyze")):
    # Sanitize URL input
    url = sanitize_input(url, 2048)
    if not url.startswith(("http://", "https://")):
        return {"error": "Invalid URL format"}
    
    # Check if URL already analyzed
    db = SessionLocal()
    try:
        existing_analysis = db.query(ApplicationUrl).filter(
            ApplicationUrl.url_list.contains([url])
        ).first()
        
        if existing_analysis:
            url_count = len(existing_analysis.url_list) if existing_analysis.url_list else 0
            return {
                "status": "already_analyzed",
                "message": f"URL '{url}' is already present in database",
                "analysis_id": existing_analysis.id,
                "analyzed_at": existing_analysis.created_at.isoformat(),
                "total_urls_in_session": url_count,
                "existing_data": {
                    "url_list": existing_analysis.url_list,
                    "url_summary": existing_analysis.url_summary
                }
            }
    except Exception as e:
        print(f"Error checking for duplicates: {e}")
    finally:
        db.close()
    
    try:
        response = requests.get(url, headers=HEADERS)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        
        # Extract all links and convert to absolute URLs
        raw_links = [a.get("href") for a in soup.find_all("a", href=True)]
        absolute_links = []
        
        for link in raw_links:
            abs_link = get_absolute_url(url, link)
            if abs_link and abs_link not in absolute_links:
                absolute_links.append(abs_link)
        
        # Process all found links
        links_to_process = absolute_links
        
        # Analyze each link in detail
        detailed_summaries = {}
        for link in links_to_process:
            print(f"Processing: {link}")
            detailed_summaries[link] = summarize_url(link)
        
        # Store analysis data in JSON format
        db = SessionLocal()
        try:
            # Ensure default user exists
            default_user = db.query(User).filter(User.id == 1).first()
            if not default_user:
                from app.core.security import get_password_hash
                import secrets
                default_user = User(
                    name="Default User",
                    email="default@example.com",
                    password=get_password_hash("defaultpass123"),
                    secret_key=secrets.token_urlsafe(32),
                    auth_provider="system",
                    status=1
                )
                db.add(default_user)
                db.commit()
                db.refresh(default_user)
                print(f"Created default user with ID: {default_user.id}")
            
            url_list_json = links_to_process
            url_summary_json = {link: detailed_summaries.get(link, {}).get('detailed_summary', 'No summary') 
                               for link in links_to_process}
            list_summary_json = {link: detailed_summaries.get(link, {}) for link in links_to_process}
            
            # Create new ApplicationUrl record
            new_analysis = ApplicationUrl(
                user_id=default_user.id,
                main_url=url,
                url_list=url_list_json,
                url_summary=url_summary_json,
                list_summary=list_summary_json,
                status=1
            )
            db.add(new_analysis)
            db.commit()
            db.refresh(new_analysis)
            print(f"✅ Successfully saved analysis to database: ID {new_analysis.id}, {len(links_to_process)} URLs")
        except Exception as e:
            print(f"❌ Database save error: {e}")
            import traceback
            traceback.print_exc()
            db.rollback()
        finally:
            db.close()
        
        # Extract page title and meta description
        title = soup.title.string if soup.title else ""
        meta_desc = ""
        meta = soup.find("meta", attrs={"name": "description"})
        if meta:
            meta_desc = meta.get("content", "")
        
        return {
            "url": sanitize_input(url),
            "title": sanitize_input(title),
            "meta_description": sanitize_input(meta_desc),
            "total_links_found": len(absolute_links),
            "links_processed": len(links_to_process),
            "all_links": [sanitize_input(link) for link in absolute_links],
            "detailed_analysis": detailed_summaries
        }
    except Exception as e:
        return {"error": str(e)}

# CRUD APIs for Registration Table
from pydantic import BaseModel
from typing import Optional

class UserCreate(BaseModel):
    name: str
    email: str
    mobile: Optional[str] = None
    password: str
    auth_provider: Optional[str] = "local"

class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    mobile: Optional[str] = None
    password: Optional[str] = None
    status: Optional[int] = None

@app.post("/users", tags=["Users"])
def create_user(user_data: UserCreate):
    """Create a new user"""
    db = SessionLocal()
    try:
        # Check if email exists
        existing_user = db.query(User).filter(User.email == user_data.email).first()
        if existing_user:
            return {"error": "Email already exists"}
        
        from app.core.security import get_password_hash
        import secrets
        
        new_user = User(
            name=user_data.name,
            email=user_data.email,
            mobile=user_data.mobile,
            password=get_password_hash(user_data.password),
            secret_key=secrets.token_urlsafe(32),
            auth_provider=user_data.auth_provider,
            status=1
        )
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        return {
            "id": new_user.id,
            "name": new_user.name,
            "email": new_user.email,
            "mobile": new_user.mobile,
            "auth_provider": new_user.auth_provider,
            "status": new_user.status,
            "created_at": new_user.created_at
        }
    except Exception as e:
        db.rollback()
        return {"error": str(e)}
    finally:
        db.close()

@app.get("/users/{user_id}", tags=["Users"])
def get_user(user_id: int):
    """Get user by ID"""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"error": "User not found"}
        
        return {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "mobile": user.mobile,
            "auth_provider": user.auth_provider,
            "status": user.status,
            "created_at": user.created_at
        }
    except Exception as e:
        return {"error": str(e)}
    finally:
        db.close()

@app.get("/users", tags=["Users"])
def get_all_users():
    """Get all users"""
    db = SessionLocal()
    try:
        users = db.query(User).all()
        return {
            "total_users": len(users),
            "users": [{
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "mobile": user.mobile,
                "auth_provider": user.auth_provider,
                "status": user.status,
                "created_at": user.created_at
            } for user in users]
        }
    except Exception as e:
        return {"error": str(e)}
    finally:
        db.close()

@app.put("/users/{user_id}", tags=["Users"])
def update_user(user_id: int, user_data: UserUpdate):
    """Update user by ID"""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"error": "User not found"}
        
        # Update fields if provided
        if user_data.name:
            user.name = user_data.name
        if user_data.email:
            # Check if new email already exists
            existing = db.query(User).filter(User.email == user_data.email, User.id != user_id).first()
            if existing:
                return {"error": "Email already exists"}
            user.email = user_data.email
        if user_data.mobile is not None:
            user.mobile = user_data.mobile
        if user_data.password:
            from app.core.security import get_password_hash
            user.password = get_password_hash(user_data.password)
        if user_data.status is not None:
            user.status = user_data.status
        
        db.commit()
        db.refresh(user)
        
        return {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "mobile": user.mobile,
            "auth_provider": user.auth_provider,
            "status": user.status,
            "created_at": user.created_at
        }
    except Exception as e:
        db.rollback()
        return {"error": str(e)}
    finally:
        db.close()

@app.delete("/users/{user_id}", tags=["Users"])
def delete_user(user_id: int):
    """Delete user by ID"""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"error": "User not found"}
        
        db.delete(user)
        db.commit()
        
        return {"message": f"User {user_id} deleted successfully"}
    except Exception as e:
        db.rollback()
        return {"error": str(e)}
    finally:
        db.close()

# READ and DELETE APIs for Application URL Table
@app.get("/analysis/{analysis_id}", tags=["Website Analysis"])
def get_analysis(analysis_id: int):
    """Get website analysis by ID"""
    db = SessionLocal()
    try:
        analysis = db.query(ApplicationUrl).filter(ApplicationUrl.id == analysis_id).first()
        if not analysis:
            return {"error": "Analysis not found"}
        
        return {
            "id": analysis.id,
            "user_id": analysis.user_id,
            "main_url": analysis.main_url,
            "url_list": analysis.url_list,
            "url_summary": analysis.url_summary,
            "list_summary": analysis.list_summary,
            "status": analysis.status,
            "created_at": analysis.created_at,
            "total_urls": len(analysis.url_list) if analysis.url_list else 0
        }
    except Exception as e:
        return {"error": str(e)}
    finally:
        db.close()

@app.get("/analysis", tags=["Website Analysis"])
def get_all_analysis():
    """Get all website analysis sessions"""
    db = SessionLocal()
    try:
        analyses = db.query(ApplicationUrl).order_by(ApplicationUrl.created_at.desc()).all()
        
        return {
            "total_sessions": len(analyses),
            "analyses": [{
                "id": analysis.id,
                "user_id": analysis.user_id,
                "main_url": analysis.main_url,
                "url_count": len(analysis.url_list) if analysis.url_list else 0,
                "sample_urls": analysis.url_list[:3] if analysis.url_list else [],
                "status": analysis.status,
                "created_at": analysis.created_at
            } for analysis in analyses]
        }
    except Exception as e:
        return {"error": str(e)}
    finally:
        db.close()

@app.delete("/analysis/{analysis_id}", tags=["Website Analysis"])
def delete_analysis(analysis_id: int):
    """Delete website analysis by ID"""
    db = SessionLocal()
    try:
        analysis = db.query(ApplicationUrl).filter(ApplicationUrl.id == analysis_id).first()
        if not analysis:
            return {"error": "Analysis not found"}
        
        url_count = len(analysis.url_list) if analysis.url_list else 0
        db.delete(analysis)
        db.commit()
        
        return {
            "message": f"Analysis {analysis_id} deleted successfully",
            "deleted_urls": url_count
        }
    except Exception as e:
        db.rollback()
        return {"error": str(e)}
    finally:
        db.close()

# Chatbot API
class ChatRequest(BaseModel):
    message: str

class SimpleUserCreate(BaseModel):
    email: str
    username: str
    password: str
    full_name: Optional[str] = None

@app.post("/simple-register", tags=["Debug"])
def simple_register(user_data: SimpleUserCreate):
    """Simple registration endpoint for testing"""
    try:
        from app.api.v1.modules.auth.service import AuthService
        from app.db.session import get_db
        
        # Convert to UserCreate format
        from app.api.v1.modules.dashboard.schemas import UserCreate
        user_create_data = UserCreate(
            email=user_data.email,
            username=user_data.username,
            password=user_data.password,
            full_name=user_data.full_name
        )
        
        # Get database session
        db = next(get_db())
        
        # Register user
        user = AuthService.register_user(db, user_create_data)
        
        return {
            "status": "success",
            "message": "User registered successfully",
            "user_id": user.id,
            "email": user.email
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }

@app.post("/chatbot", tags=["Chatbot"])
def chat_with_bot(chat_request: ChatRequest):
    """Chat with the AI-powered website analysis chatbot"""
    try:
        # Import chatbot functions
        from agent.chatbot import process_query
        
        # Process the user's message
        response = process_query(chat_request.message)
        
        return {
            "user_message": chat_request.message,
            "bot_response": response,
            "status": "success"
        }
    except Exception as e:
        return {
            "user_message": chat_request.message,
            "bot_response": "Sorry, I encountered an error processing your request.",
            "error": str(e),
            "status": "error"
        }

# Debug endpoint for registration
@app.post("/debug-register", tags=["Debug"])
def debug_register(data: dict):
    """Debug registration data format"""
    try:
        print(f"Received data: {data}")
        
        # Try to create UserCreate object
        from app.api.v1.modules.dashboard.schemas import UserCreate
        user_data = UserCreate(**data)
        
        return {
            "status": "success",
            "message": "Data validation passed",
            "parsed_data": {
                "email": user_data.email,
                "username": user_data.username,
                "full_name": user_data.full_name,
                "password": "[HIDDEN]"
            }
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "received_data": data
        }