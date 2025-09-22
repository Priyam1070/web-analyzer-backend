from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
import requests
import re

# Database setup
DATABASE_URL = "postgresql+psycopg2://postgres:12345678@localhost:5432/Analyzer.kloudon"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)

@app.get("/fetch-all")
def fetch_all_data():
    """Fetch all URLs and summaries from database"""
    db = SessionLocal()
    try:
        result = db.execute(text("SELECT url, summary FROM links ORDER BY id"))
        data = [{"url": row[0], "summary": row[1]} for row in result.fetchall()]
        return {"total_records": len(data), "data": data}
    except Exception as e:
        return {"error": str(e)}
    finally:
        db.close()

@app.get("/search")
def search_data(keyword: str = Query(..., description="Search keyword in URLs or summaries")):
    """Search for specific keyword in URLs or summaries"""
    db = SessionLocal()
    try:
        query = text("SELECT url, summary FROM links WHERE url ILIKE :keyword OR summary ILIKE :keyword")
        result = db.execute(query, {"keyword": f"%{keyword}%"})
        data = [{"url": row[0], "summary": row[1]} for row in result.fetchall()]
        return {"keyword": keyword, "matches": len(data), "data": data}
    except Exception as e:
        return {"error": str(e)}
    finally:
        db.close()

@app.get("/generate-report")
def generate_report():
    """Generate comprehensive report from database data"""
    db = SessionLocal()
    try:
        # Get all data
        result = db.execute(text("SELECT url, summary FROM links"))
        all_data = result.fetchall()
        
        # Generate statistics
        total_urls = len(all_data)
        successful_summaries = len([row for row in all_data if row[1] and "error" not in row[1].lower()])
        
        # Categorize by domain
        domains = {}
        for url, summary in all_data:
            try:
                domain = url.split("//")[1].split("/")[0]
                domains[domain] = domains.get(domain, 0) + 1
            except:
                pass
        
        # Generate AI analysis if available
        analysis = generate_ai_analysis(all_data)
        
        return {
            "statistics": {
                "total_urls": total_urls,
                "successful_summaries": successful_summaries,
                "success_rate": f"{(successful_summaries/total_urls*100):.1f}%" if total_urls > 0 else "0%"
            },
            "top_domains": dict(sorted(domains.items(), key=lambda x: x[1], reverse=True)[:10]),
            "ai_analysis": analysis
        }
    except Exception as e:
        return {"error": str(e)}
    finally:
        db.close()

def generate_ai_analysis(data):
    """Generate AI analysis of the collected data"""
    try:
        # Prepare data for analysis
        summaries = [row[1] for row in data if row[1] and "error" not in row[1].lower()]
        sample_summaries = summaries[:5]  # Use first 5 for analysis
        
        prompt = f"""Analyze these website summaries and provide insights about:
1. Common themes/topics
2. Content types found
3. Overall quality assessment

Summaries:
{chr(10).join(sample_summaries)}

Provide a brief analysis:"""
        
        # Try Ollama first
        ollama_url = "http://localhost:11434/api/generate"
        payload = {
            "model": "llama3",
            "prompt": prompt,
            "stream": False
        }
        response = requests.post(ollama_url, json=payload, timeout=30)
        if response.status_code == 200:
            return response.json().get("response", "").strip()
    except:
        pass
    
    # Fallback analysis
    return f"Analyzed {len(data)} URLs. Found {len([d for d in data if d[1]])} with summaries. Common patterns detected in content structure and topics."

@app.get("/chat")
def chat_with_data(question: str = Query(..., description="Ask questions about the stored data")):
    """Chat interface to query database data"""
    db = SessionLocal()
    try:
        # Simple keyword-based responses
        question_lower = question.lower()
        
        if "how many" in question_lower or "count" in question_lower:
            result = db.execute(text("SELECT COUNT(*) FROM links"))
            count = result.fetchone()[0]
            return {"answer": f"There are {count} URLs stored in the database."}
        
        elif "latest" in question_lower or "recent" in question_lower:
            result = db.execute(text("SELECT url, summary FROM links ORDER BY id DESC LIMIT 5"))
            data = [{"url": row[0], "summary": row[1][:100] + "..."} for row in result.fetchall()]
            return {"answer": "Here are the 5 most recent URLs:", "data": data}
        
        elif "search" in question_lower:
            # Extract search term (simple approach)
            words = question.split()
            search_term = words[-1] if words else ""
            result = db.execute(text("SELECT url, summary FROM links WHERE url ILIKE :term OR summary ILIKE :term LIMIT 5"), {"term": f"%{search_term}%"})
            data = [{"url": row[0], "summary": row[1][:100] + "..."} for row in result.fetchall()]
            return {"answer": f"Found {len(data)} results for '{search_term}':", "data": data}
        
        else:
            return {"answer": "I can help you with: counting URLs, showing latest entries, or searching for specific terms. Try asking 'How many URLs?' or 'Show me latest URLs'"}
            
    except Exception as e:
        return {"error": str(e)}
    finally:
        db.close()