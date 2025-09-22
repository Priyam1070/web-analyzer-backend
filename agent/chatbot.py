from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
import requests
import re
from bs4 import BeautifulSoup

# Database setup
DATABASE_URL = "postgresql+psycopg2://postgres:12345678@localhost:5432/Analyzer.kloudon"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)

def get_database_count():
    """Get total count of analyzed websites in database"""
    db = SessionLocal()
    try:
        result = db.execute(text("SELECT COUNT(*) FROM application_url"))
        return result.fetchone()[0]
    except:
        return 0
    finally:
        db.close()

def search_database(keyword):
    """Search database for keyword in URLs and summaries"""
    db = SessionLocal()
    try:
        query = text("SELECT url_list, url_summary FROM application_url WHERE url_list::text ILIKE :keyword OR url_summary::text ILIKE :keyword LIMIT 3")
        result = db.execute(query, {"keyword": f"%{keyword}%"})
        data = result.fetchall()
        if data:
            response = f"Found {len(data)} analysis sessions matching '{keyword}':\n\n"
            for i, (url_list, url_summary) in enumerate(data, 1):
                response += f"Session {i}:\n"
                if url_list:
                    for url in url_list[:3]:
                        summary = url_summary.get(url, 'No summary') if url_summary else 'No summary'
                        response += f"  • {url}\n    {summary[:100]}...\n"
                response += "\n"
            return response
        else:
            return f"No matches found for '{keyword}' in analyzed websites."
    except Exception as e:
        return f"Search error: {str(e)}"
    finally:
        db.close()

def get_website_analysis(url_fragment):
    """Get detailed analysis for a specific website"""
    db = SessionLocal()
    try:
        query = text("SELECT url_list, url_summary FROM application_url WHERE url_list::text ILIKE :url LIMIT 1")
        result = db.execute(query, {"url": f"%{url_fragment}%"})
        data = result.fetchone()
        if data:
            url_list, url_summary = data
            if url_list:
                for url in url_list:
                    if url_fragment.lower() in url.lower():
                        summary = url_summary.get(url, 'No summary available') if url_summary else 'No summary available'
                        return f"Analysis for {url}:\n\n{summary}"
            return f"Found session but no specific match for '{url_fragment}'"
        else:
            return f"No analysis found for websites containing '{url_fragment}'"
    except Exception as e:
        return f"Analysis retrieval error: {str(e)}"
    finally:
        db.close()

def get_analysis_stats():
    """Get statistics about analyzed websites"""
    db = SessionLocal()
    try:
        session_count = db.execute(text("SELECT COUNT(*) FROM application_url")).fetchone()[0]
        
        response = f"Website Analysis Database Stats:\n"
        response += f"• Total analysis sessions: {session_count}\n"
        
        if session_count > 0:
            recent_result = db.execute(text("SELECT url_list, created_at FROM application_url ORDER BY id DESC LIMIT 1"))
            recent_data = recent_result.fetchone()
            if recent_data:
                url_list, created_at = recent_data
                response += f"• Latest session: {created_at.strftime('%Y-%m-%d %H:%M')}\n"
                if url_list:
                    response += f"  Analyzed {len(url_list)} URLs\n"
        
        return response
    except Exception as e:
        return f"Stats error: {str(e)}"
    finally:
        db.close()

def get_latest_urls():
    """Get latest analysis sessions from database"""
    db = SessionLocal()
    try:
        result = db.execute(text("SELECT url_list, created_at FROM application_url ORDER BY id DESC LIMIT 3"))
        data = result.fetchall()
        if data:
            response = "Latest analysis sessions:\n\n"
            for i, (url_list, created_at) in enumerate(data, 1):
                response += f"{i}. Session from {created_at.strftime('%Y-%m-%d %H:%M')}\n"
                if url_list:
                    for url in url_list[:2]:
                        response += f"   • {url}\n"
                response += "\n"
            return response
        else:
            return "No analysis sessions found."
    except Exception as e:
        return f"Database error: {str(e)}"
    finally:
        db.close()

def get_all_websites():
    """Get all websites from database"""
    db = SessionLocal()
    try:
        result = db.execute(text("SELECT url_list FROM application_url ORDER BY id"))
        all_urls = []
        for row in result.fetchall():
            if row[0]:
                all_urls.extend(row[0])
        
        if all_urls:
            response = f"All {len(all_urls)} analyzed websites:\n\n"
            for i, url in enumerate(all_urls, 1):
                response += f"{i}. {url}\n"
            return response
        else:
            return "No websites found in database."
    except Exception as e:
        return f"Database error: {str(e)}"
    finally:
        db.close()

def extract_specific_information(url, info_type):
    """Extract specific information like contact, pricing, etc. from URL"""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36"
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        all_text = soup.get_text()
        
        result = {}
        
        if info_type == 'contact':
            # Extract phone numbers
            phone_patterns = [
                r'\+?91[\s-]?[6-9]\d{9}',  # Indian mobile
                r'\+?\d{1,4}[\s-]?\(?\d{3,4}\)?[\s-]?\d{3,4}[\s-]?\d{3,4}',
                r'\b[6-9]\d{9}\b',  # 10 digit mobile
                r'\b0\d{2,4}[\s-]?\d{6,8}\b'  # Landline
            ]
            phones = []
            for pattern in phone_patterns:
                phones.extend(re.findall(pattern, all_text))
            result['phones'] = list(set(phones))[:3]
            
            # Extract emails
            email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
            emails = re.findall(email_pattern, all_text)
            result['emails'] = list(set(emails))[:3]
            
            # Extract addresses
            address_keywords = ['address', 'location', 'office', 'campus', 'situated', 'located']
            address_lines = []
            lines = all_text.split('\n')
            for i, line in enumerate(lines):
                line = line.strip()
                if any(keyword in line.lower() for keyword in address_keywords) and len(line) > 15:
                    # Get context around address
                    context = []
                    for j in range(max(0, i-1), min(len(lines), i+2)):
                        ctx_line = lines[j].strip()
                        if len(ctx_line) > 5:
                            context.append(ctx_line)
                    if context:
                        address_lines.extend(context)
            result['addresses'] = address_lines[:3]
        
        elif info_type == 'pricing':
            # Extract pricing information
            pricing_patterns = [
                r'₹[\s]?[\d,]+',  # Indian Rupee
                r'\$[\s]?[\d,]+',  # Dollar
                r'Rs[\s]?[\d,]+',  # Rupees
                r'[\d,]+[\s]?(?:per|/)[\s]?(?:month|year|annual)',
                r'(?:free|premium|basic|pro|starter)[\s]*:?[\s]*₹?\$?[\d,]*'
            ]
            
            pricing_info = []
            for pattern in pricing_patterns:
                matches = re.findall(pattern, all_text, re.IGNORECASE)
                pricing_info.extend(matches)
            
            # Also look for plan names and descriptions
            plan_keywords = ['plan', 'package', 'subscription', 'pricing', 'cost', 'fee']
            lines = all_text.split('\n')
            for i, line in enumerate(lines):
                line = line.strip()
                if any(keyword in line.lower() for keyword in plan_keywords) and len(line) > 10:
                    # Get surrounding context
                    for j in range(max(0, i-2), min(len(lines), i+3)):
                        ctx_line = lines[j].strip()
                        if len(ctx_line) > 5 and any(char.isdigit() or char in '₹$' for char in ctx_line):
                            pricing_info.append(ctx_line)
            
            result['pricing'] = list(set(pricing_info))[:10]
        
        elif info_type == 'services':
            # Extract services/features
            service_keywords = ['service', 'offer', 'feature', 'facility', 'program', 'course']
            services = []
            lines = all_text.split('\n')
            for line in lines:
                line = line.strip()
                if any(keyword in line.lower() for keyword in service_keywords) and len(line) > 15:
                    services.append(line)
            result['services'] = services[:8]
        
        elif info_type == 'admission':
            # Extract admission information
            admission_keywords = ['admission', 'apply', 'enrollment', 'join', 'eligibility', 'requirement']
            admission_info = []
            lines = all_text.split('\n')
            for line in lines:
                line = line.strip()
                if any(keyword in line.lower() for keyword in admission_keywords) and len(line) > 15:
                    admission_info.append(line)
            result['admission'] = admission_info[:8]
        
        return result
        
    except Exception as e:
        return {'error': str(e)}

def extract_comprehensive_details(url, keywords=[]):
    """Extract comprehensive details from a URL based on keywords"""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36"
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Extract content based on keywords
        relevant_content = ""
        
        # If keywords provided, search for specific content
        if keywords:
            # Special handling for contact information
            if any(word in keywords for word in ['contact', 'phone', 'email', 'address']):
                # Extract contact details directly
                contact_info = extract_contact_details(url)
                if 'error' not in contact_info:
                    contact_text = ""
                    if contact_info.get('phones'):
                        contact_text += f"📞 Phone: {', '.join(contact_info['phones'])}\n"
                    if contact_info.get('emails'):
                        contact_text += f"📧 Email: {', '.join(contact_info['emails'])}\n"
                    if contact_info.get('addresses'):
                        contact_text += f"📍 Address: {contact_info['addresses'][0]}\n"
                    
                    if contact_text:
                        relevant_content += f"\n{contact_text}\n" + "-"*50 + "\n"
            
            # Look for elements containing keywords
            for keyword in keywords:
                # Search in class names, ids, and text content
                elements = soup.find_all(['div', 'section', 'table', 'ul', 'ol', 'p', 'h1', 'h2', 'h3'], 
                                       string=re.compile(keyword, re.I))
                elements.extend(soup.find_all(['div', 'section', 'table', 'ul', 'ol'], 
                                            class_=re.compile(keyword, re.I)))
                elements.extend(soup.find_all(['div', 'section', 'table'], 
                                            id=re.compile(keyword, re.I)))
                
                for element in elements[:3]:
                    text = element.get_text(separator='\n', strip=True)
                    if len(text) > 20:
                        relevant_content += f"\n{text}\n" + "-"*50 + "\n"
        
        # If no keyword-specific content or keywords not provided, get general content
        if not relevant_content or not keywords:
            # Get all meaningful text content
            all_text = soup.get_text()
            lines = all_text.split('\n')
            content_lines = []
            
            # If keywords provided, filter lines containing keywords
            if keywords:
                for line in lines:
                    line = line.strip()
                    if any(keyword.lower() in line.lower() for keyword in keywords) and len(line) > 10:
                        # Include context (2 lines before and after)
                        line_index = lines.index(line)
                        for j in range(max(0, line_index-2), min(len(lines), line_index+3)):
                            context_line = lines[j].strip()
                            if len(context_line) > 3 and context_line not in content_lines:
                                content_lines.append(context_line)
                        content_lines.append("-"*40)
            else:
                # Get general page content (first meaningful paragraphs)
                paragraphs = soup.find_all('p')
                for p in paragraphs[:10]:
                    text = p.get_text(strip=True)
                    if len(text) > 30:
                        content_lines.append(text)
                        content_lines.append("-"*30)
            
            if content_lines:
                new_content = '\n'.join(content_lines[:50])  # Limit content
                if len(new_content) > len(relevant_content):
                    relevant_content = new_content
        
        return {
            'content': relevant_content if relevant_content else 'No relevant content found',
            'url': url
        }
    except Exception as e:
        return {'error': str(e), 'url': url}

def extract_pricing_details(url):
    """Extract pricing details from a live URL"""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36"
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Extract pricing-related content
        pricing_text = ""
        
        # Look for pricing tables, divs, sections with broader search
        pricing_elements = soup.find_all(['div', 'section', 'table', 'ul', 'ol', 'article'], 
                                       class_=re.compile(r'pric|plan|cost|fee|subscription|package', re.I))
        
        # Also search by id
        pricing_elements.extend(soup.find_all(['div', 'section', 'table'], 
                                            id=re.compile(r'pric|plan|cost|fee', re.I)))
        
        for element in pricing_elements[:5]:  # Check more elements
            text = element.get_text(separator='\n', strip=True)
            if len(text) > 30:  # Only include substantial content
                pricing_text += f"\n{text}\n" + "-"*50 + "\n"
        
        # If no specific pricing elements found, look for text containing pricing keywords
        if not pricing_text or len(pricing_text) < 100:
            all_text = soup.get_text()
            lines = all_text.split('\n')
            pricing_lines = []
            
            for i, line in enumerate(lines):
                line = line.strip()
                if any(word in line.lower() for word in ['₹', '$', '€', 'price', 'cost', 'plan', 'subscription', 'fee', 'month', 'year', 'annual', 'free', 'premium', 'basic', 'pro']):
                    if len(line) > 5 and len(line) < 300:
                        # Include more context (2 lines before and after)
                        context_lines = []
                        for j in range(max(0, i-2), min(len(lines), i+3)):
                            context_line = lines[j].strip()
                            if len(context_line) > 3:
                                context_lines.append(context_line)
                        
                        if context_lines:
                            pricing_lines.extend(context_lines)
                            pricing_lines.append("-"*40)
            
            if pricing_lines:
                new_pricing_text = '\n'.join(pricing_lines[:30])  # More content
                if len(new_pricing_text) > len(pricing_text):
                    pricing_text = new_pricing_text
        
        return {
            'pricing_text': pricing_text if pricing_text else 'No specific pricing information found',
            'url': url
        }
    except Exception as e:
        return {'error': str(e), 'url': url}

def extract_contact_details(url):
    """Extract contact details from a live URL"""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36"
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        text = soup.get_text()
        
        # Extract phone numbers
        phone_patterns = [
            r'\+?\d{1,4}[\s-]?\(?\d{1,4}\)?[\s-]?\d{1,4}[\s-]?\d{1,9}',
            r'\b\d{10}\b',
            r'\b\d{3}[\s-]\d{3}[\s-]\d{4}\b'
        ]
        phones = []
        for pattern in phone_patterns:
            phones.extend(re.findall(pattern, text))
        
        # Extract email addresses
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, text)
        
        # Extract address (look for common address keywords)
        address_lines = []
        lines = text.split('\n')
        for line in lines:
            if any(word in line.lower() for word in ['address', 'location', 'street', 'road', 'city', 'agra']):
                if len(line.strip()) > 10 and len(line.strip()) < 200:
                    address_lines.append(line.strip())
        
        return {
            'phones': list(set(phones))[:3],  # Remove duplicates, limit to 3
            'emails': list(set(emails))[:3],
            'addresses': address_lines[:3],
            'url': url
        }
    except Exception as e:
        return {'error': str(e), 'url': url}

def get_comprehensive_context(question):
    """Get comprehensive context from all relevant summaries"""
    question_words = question.lower().split()
    meaningful_words = [w for w in question_words if len(w) > 2 and w not in ['what', 'where', 'when', 'how', 'why', 'tell', 'about', 'the', 'and', 'for', 'with', 'that', 'this', 'are', 'can', 'you']]
    
    all_relevant_data = ""
    
    try:
        db = SessionLocal()
        # Search for any matching content in summaries
        for word in meaningful_words[:3]:  # Check up to 3 keywords
            query = text("SELECT url_list, url_summary, list_summary FROM application_url WHERE url_list::text ILIKE :keyword OR url_summary::text ILIKE :keyword OR list_summary::text ILIKE :keyword")
            result = db.execute(query, {"keyword": f"%{word}%"})
            data = result.fetchall()
            
            for url_list, url_summary, list_summary in data:
                if url_summary:
                    for url, summary in url_summary.items():
                        if word.lower() in summary.lower():
                            all_relevant_data += f"\n=== {url} ===\n{summary}\n"
        
        # If no specific matches, get all recent summaries
        if not all_relevant_data:
            query = text("SELECT url_list, url_summary FROM application_url ORDER BY id DESC LIMIT 2")
            result = db.execute(query)
            data = result.fetchall()
            
            for url_list, url_summary in data:
                if url_summary:
                    for url, summary in list(url_summary.items())[:2]:  # Limit to 2 URLs per session
                        all_relevant_data += f"\n=== {url} ===\n{summary}\n"
        
        db.close()
    except Exception as e:
        print(f"Database error: {e}")
    
    return all_relevant_data

def analyze_question_with_ai(question):
    """Use AI to understand the natural language question and extract intent"""
    try:
        # Try using Ollama AI for natural language understanding
        ollama_url = "http://localhost:11434/api/generate"
        
        prompt = f"""Analyze this question and determine what the user wants. Respond with ONLY one word from these options:
- pricing (if asking about prices, costs, fees, plans, subscription rates)
- contact (if asking about phone, email, address, how to reach/contact)
- services (if asking about what they do, offer, provide, features)
- admission (if asking about how to apply, join, enroll)
- url_list (if asking to show/list all URLs or links)
- general (if asking for basic information about a company/website)

Question: "{question}"

Intent:"""
        
        payload = {
            "model": "llama3",
            "prompt": prompt,
            "stream": False
        }
        
        response = requests.post(ollama_url, json=payload, timeout=10)
        if response.status_code == 200:
            ai_response = response.json().get("response", "").strip().lower()
            # Extract the intent from AI response
            valid_intents = ['pricing', 'contact', 'services', 'admission', 'url_list', 'general']
            for intent in valid_intents:
                if intent in ai_response:
                    return intent
    except Exception as e:
        print(f"AI analysis failed: {e}")
    
    # Fallback to simple analysis if AI is not available
    return analyze_question_fallback(question)

def analyze_question_fallback(question):
    """Fallback analysis when AI is not available"""
    question_lower = question.lower().strip()
    
    # Simple but effective analysis
    if any(word in question_lower for word in ['price', 'cost', 'fee', 'plan', 'subscription', 'pricing', 'charges', 'rates', 'money']):
        return 'pricing'
    elif any(word in question_lower for word in ['contact', 'reach', 'call', 'email', 'phone', 'address']):
        return 'contact'
    elif any(word in question_lower for word in ['service', 'offer', 'feature', 'provide', 'facility']) and 'price' not in question_lower:
        return 'services'
    elif any(word in question_lower for word in ['admission', 'apply', 'enrollment', 'join']):
        return 'admission'
    elif any(word in question_lower for word in ['urls', 'links']) and any(word in question_lower for word in ['show', 'list', 'all']):
        return 'url_list'
    else:
        return 'general'

def analyze_question_intent(question):
    """Main function to analyze question intent using AI first, then fallback"""
    return analyze_question_with_ai(question)

def extract_website_from_question(question, comprehensive_data):
    """Extract website name from question by checking against stored URLs"""
    question_words = question.lower().split()
    
    # First check for direct domain mentions
    for word in question_words:
        if any(domain in word for domain in ['.com', '.in', '.org', '.net', '.co']):
            return word
    
    # Then check for website names that appear in stored URLs
    lines = comprehensive_data.split('\n')
    for word in question_words:
        if len(word) > 3 and word not in ['tell', 'about', 'what', 'show', 'list', 'all', 'the', 'and', 'for', 'with', 'how', 'contact', 'price', 'service', 'details', 'give', 'get']:
            for line in lines:
                if line.startswith('=== ') and line.endswith(' ==='):
                    url = line.replace('=== ', '').replace(' ===', '').strip()
                    # More flexible matching for website names
                    if (word in url.lower() or 
                        'jagadguru' in url.lower() and 'jagad' in word.lower()):
                        return word
    
    return None

def get_intelligent_response_with_live_data(question):
    """Get intelligent response by understanding the full question context"""
    # Get comprehensive context from database
    comprehensive_data = get_comprehensive_context(question)
    
    if not comprehensive_data:
        return f"I have access to {get_database_count()} analyzed websites, but I couldn't find specific information about '{question}'. Try asking about topics like schools, companies, or specific websites that might have been analyzed."
    
    # Analyze the question intent
    intent = analyze_question_intent(question)
    website_filter = extract_website_from_question(question, comprehensive_data)
    
    print(f"Question: {question}")
    print(f"Detected Intent: {intent}")
    print(f"Detected Website: {website_filter}")
    
    # Handle URL listing requests
    if intent == 'url_list':
        lines = comprehensive_data.split('\n')
        all_urls = []
        for line in lines:
            if line.startswith('=== ') and line.endswith(' ==='):
                url = line.replace('=== ', '').replace(' ===', '').strip()
                if url.startswith('http'):
                    if website_filter:
                        if website_filter.lower() in url.lower():
                            all_urls.append(url)
                    else:
                        all_urls.append(url)
        
        if all_urls:
            website_name = website_filter.title() if website_filter else "all analyzed websites"
            response = f"Here are all the URLs for {website_name}:\n\n"
            for i, url in enumerate(all_urls, 1):
                response += f"{i}. {url}\n"
            response += f"\nTotal: {len(all_urls)} URLs found."
            return response
        else:
            return "No URLs found for the specified website."
    
    # Handle general information requests
    elif intent == 'general':
        lines = comprehensive_data.split('\n')
        website_info = []
        current_url = ""
        
        for line in lines:
            if line.startswith('=== ') and line.endswith(' ==='):
                current_url = line.replace('=== ', '').replace(' ===', '').strip()
            elif 'The main content discusses:' in line and current_url:
                if website_filter:
                    if website_filter.lower() in current_url.lower():
                        content_start = line.find('The main content discusses:') + 27
                        content = line[content_start:content_start+300].strip()
                        if content and len(content) > 50:
                            content = content.replace('...', '').strip()
                            website_info.append(content)
                else:
                    content_start = line.find('The main content discusses:') + 27
                    content = line[content_start:content_start+300].strip()
                    if content and len(content) > 50:
                        content = content.replace('...', '').strip()
                        website_info.append(content)
        
        if website_info:
            website_name = website_filter.title() if website_filter else "the website"
            response = f"{website_name} - {website_info[0]}"
            response += f"\n\nWould you like specific information like contact details, pricing, or services?"
            return response
        else:
            return f"I have information about the website. What specific aspect would you like to know about?"
    
    # Handle specific information requests (contact, pricing, services, admission)
    else:
        # Extract URLs for the specific website
        lines = comprehensive_data.split('\n')
        all_urls = []
        for line in lines:
            if line.startswith('=== ') and line.endswith(' ==='):
                url = line.replace('=== ', '').replace(' ===', '').strip()
                if url.startswith('http') and url not in all_urls:
                    if website_filter:
                        if website_filter.lower() in url.lower():
                            all_urls.append(url)
                    else:
                        all_urls.append(url)
        
        if not all_urls:
            return f"Found website information but no valid URLs to extract live data from."
        
        # Extract specific information from URLs based on intent
        response = f"Let me fetch the {intent} information for you:\n\n"
        found_info = False
        
        for url in all_urls[:3]:  # Check up to 3 URLs
            print(f"Extracting {intent} information from {url}")
            specific_info = extract_specific_information(url, intent)
            
            if 'error' not in specific_info:
                if intent == 'contact':
                    if specific_info.get('phones') or specific_info.get('emails') or specific_info.get('addresses'):
                        response += f"📞 Contact Information from {url}:\n\n"
                        if specific_info.get('phones'):
                            response += f"📞 Phone: {', '.join(specific_info['phones'])}\n"
                        if specific_info.get('emails'):
                            response += f"📧 Email: {', '.join(specific_info['emails'])}\n"
                        if specific_info.get('addresses'):
                            response += f"📍 Address: {specific_info['addresses'][0]}\n"
                        response += "\n"
                        found_info = True
                        break
            
                elif intent == 'pricing':
                    if specific_info.get('pricing'):
                        response += f"💰 Pricing Information from {url}:\n\n"
                        for price in specific_info['pricing']:
                            response += f"• {price}\n"
                        response += "\n"
                        found_info = True
                        break
                
                elif intent == 'services':
                    if specific_info.get('services'):
                        response += f"🎆 Services from {url}:\n\n"
                        for service in specific_info['services']:
                            response += f"• {service}\n"
                        response += "\n"
                        found_info = True
                        break
                
                elif intent == 'admission':
                    if specific_info.get('admission'):
                        response += f"🎓 Admission Information from {url}:\n\n"
                        for info in specific_info['admission']:
                            response += f"• {info}\n"
                        response += "\n"
                        found_info = True
                        break
        
        if found_info:
            return response
        else:
            website_name = website_filter.title() if website_filter else "the website"
            return f"I checked all available URLs for {website_name} but couldn't extract specific {intent} information. The pages may use dynamic content. Would you like me to show you the general information I have about {website_name}?"

def get_ai_response_with_context(question):
    """Get AI response with comprehensive website analysis context"""
    # First try to get intelligent response with live data
    live_response = get_intelligent_response_with_live_data(question)
    if "couldn't extract specific information" not in live_response and "couldn't find specific information" not in live_response:
        return live_response
    
    # Fallback to AI processing if available
    comprehensive_data = get_comprehensive_context(question)
    
    try:
        ollama_url = "http://localhost:11434/api/generate"
        
        if comprehensive_data:
            prompt = f"""You are an intelligent assistant with access to website analysis data. Answer this question based on the provided website summaries and your knowledge.

Question: {question}

Website Analysis Data:
{comprehensive_data}

Instructions:
- Read and understand all the website summaries provided
- Answer the question comprehensively using information from the summaries
- Provide specific details and insights from the analyzed websites
- Be conversational and helpful
- If the question asks about specific topics, extract relevant information from the summaries
- Combine information from multiple sources if relevant

Provide a detailed and informative response:"""
        else:
            prompt = f"""You are a helpful AI assistant. Answer this question naturally and conversationally.

Question: {question}

I have access to website analysis data but found no specific matches for this question. Provide a helpful general response and suggest how I might help find relevant information.

Response:"""
        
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
    except Exception as e:
        # AI service not available, return live response
        pass
    
    return live_response
    
    # Enhanced fallback response with intelligent processing
    if comprehensive_data:
        # Process the data to provide intelligent responses
        question_lower = question.lower()
        
        # Extract key information based on question type
        if any(word in question_lower for word in ['what', 'about', 'tell', 'describe']):
            # Provide comprehensive information
            return f"Based on the analyzed websites, here's what I found:\n\n{comprehensive_data}\n\nThis information comes from our website analysis database. Would you like me to search for more specific details?"
        
        elif any(word in question_lower for word in ['admission', 'apply', 'enrollment', 'join']):
            # Look for admission-related content
            admission_info = [line for line in comprehensive_data.split('\n') if any(word in line.lower() for word in ['admission', 'apply', 'enrollment', 'fee', 'process'])]
            if admission_info:
                return f"Here's admission information I found:\n\n" + '\n'.join(admission_info[:5]) + f"\n\nFull details:\n{comprehensive_data}"
            else:
                return f"Here's the information about this institution:\n\n{comprehensive_data}\n\nFor specific admission details, you may need to contact them directly."
        
        elif any(word in question_lower for word in ['academic', 'course', 'subject', 'curriculum', 'study']):
            # Look for academic content
            academic_info = [line for line in comprehensive_data.split('\n') if any(word in line.lower() for word in ['academic', 'course', 'subject', 'curriculum', 'study', 'program'])]
            if academic_info:
                return f"Here's academic information I found:\n\n" + '\n'.join(academic_info[:5]) + f"\n\nComplete details:\n{comprehensive_data}"
            else:
                return f"Here's the available information:\n\n{comprehensive_data}\n\nFor detailed academic information, please check their official website."
        
        elif any(word in question_lower for word in ['pricing', 'price', 'cost', 'fee', 'plan', 'subscription', 'payment', 'charges', 'rates']):
            print(f"PRICING LOGIC TRIGGERED for question: {question}")
            # Extract pricing URLs and fetch live pricing details
            pricing_urls = []
            lines = comprehensive_data.split('\n')
            for line in lines:
                if line.startswith('=== ') and line.endswith(' ==='):
                    url = line.replace('=== ', '').replace(' ===', '').strip()
                    if any(word in url.lower() for word in ['price', 'pricing', 'plan', 'cost']) and url not in pricing_urls:
                        pricing_urls.append(url)
            
            # Extract and sort URLs by relevance to pricing
            all_urls = []
            
            for line in lines:
                if line.startswith('=== ') and line.endswith(' ==='):
                    url = line.replace('=== ', '').replace(' ===', '').strip()
                    if url.startswith('http') and url not in all_urls:
                        all_urls.append(url)
            
            # Sort URLs by pricing relevance (pricing URLs first)
            def pricing_url_priority(url):
                url_lower = url.lower()
                if 'price' in url_lower or 'pricing' in url_lower:
                    return 0  # Highest priority
                elif 'plan' in url_lower or 'cost' in url_lower:
                    return 1  # Second priority
                elif 'subscription' in url_lower or 'fee' in url_lower:
                    return 2  # Third priority
                else:
                    return 3  # Lowest priority
            
            urls_to_check = sorted(all_urls, key=pricing_url_priority)
            
            if urls_to_check:
                response = "Let me fetch the detailed pricing information for you:\n\n"
                all_pricing_results = []
                
                # Check ALL URLs and collect pricing information
                for url in urls_to_check:
                    print(f"Checking {url} for pricing details...")
                    pricing_info = extract_pricing_details(url)
                    if 'error' not in pricing_info and pricing_info.get('pricing_text'):
                        pricing_text = pricing_info['pricing_text']
                        if len(pricing_text) > 30 and pricing_text != 'No specific pricing information found':
                            all_pricing_results.append({
                                'url': url,
                                'content': pricing_text,
                                'priority': pricing_url_priority(url)
                            })
                
                # Sort results by priority and return the best one
                if all_pricing_results:
                    # Sort by priority (lower number = higher priority)
                    all_pricing_results.sort(key=lambda x: x['priority'])
                    best_result = all_pricing_results[0]
                    
                    response += f"💰 Pricing Details from {best_result['url']}:\n\n"
                    response += best_result['content']
                    response += "\n\n"
                    
                    # If multiple results, mention other sources
                    if len(all_pricing_results) > 1:
                        response += f"(Also found pricing info on {len(all_pricing_results)-1} other pages)\n"
                    
                    return response
                
                return f"I checked all available URLs but couldn't extract detailed pricing information. The pricing pages may use dynamic content or JavaScript. Here's what I found:\n\n{comprehensive_data}\n\nFor complete pricing details, please visit the pricing page directly."
            else:
                return f"No valid URLs found for pricing extraction. Here's the available information:\n\n{comprehensive_data}"
        
        elif any(word in question_lower for word in ['contact', 'phone', 'email', 'address', 'call', 'reach']):
            # Extract contact URLs from the data format: === URL ===
            contact_urls = []
            lines = comprehensive_data.split('\n')
            for line in lines:
                if line.startswith('=== ') and line.endswith(' ==='):
                    # Extract URL from === URL === format
                    url = line.replace('=== ', '').replace(' ===', '').strip()
                    if 'contact' in url.lower() and url not in contact_urls:
                        contact_urls.append(url)
            
            if contact_urls:
                response = "Let me fetch the live contact details for you:\n\n"
                for url in contact_urls[:1]:  # Limit to 1 URL to avoid duplicates
                    print(f"Fetching contact details from: {url}")
                    contact_info = extract_contact_details(url)
                    if 'error' not in contact_info:
                        response += f"Contact Details from {url}:\n"
                        if contact_info['phones']:
                            response += f"📞 Phone: {', '.join(contact_info['phones'])}\n"
                        if contact_info['emails']:
                            response += f"📧 Email: {', '.join(contact_info['emails'])}\n"
                        if contact_info['addresses']:
                            response += f"📍 Address: {contact_info['addresses'][0]}\n"
                        response += "\n"
                    else:
                        response += f"Could not fetch live details from {url}: {contact_info.get('error', 'Unknown error')}\n\n"
                
                return response
            else:
                # If no contact URLs found, try to extract any URLs and check them
                all_urls = []
                for line in lines:
                    if line.startswith('=== ') and line.endswith(' ==='):
                        url = line.replace('=== ', '').replace(' ===', '').strip()
                        if url not in all_urls:
                            all_urls.append(url)
                
                if all_urls:
                    response = "Let me check the available URLs for contact information:\n\n"
                    for url in all_urls[:1]:  # Check first URL
                        print(f"Checking {url} for contact details...")
                        contact_info = extract_contact_details(url)
                        if 'error' not in contact_info:
                            if contact_info['phones'] or contact_info['emails']:
                                response += f"Contact Details from {url}:\n"
                                if contact_info['phones']:
                                    response += f"📞 Phone: {', '.join(contact_info['phones'])}\n"
                                if contact_info['emails']:
                                    response += f"📧 Email: {', '.join(contact_info['emails'])}\n"
                                if contact_info['addresses']:
                                    response += f"📍 Address: {contact_info['addresses'][0]}\n"
                                return response
                    
                return f"I found website information but couldn't extract specific contact details. Here's what I have:\n\n{comprehensive_data}\n\nFor accurate contact information, please visit their website directly."
        
        elif any(word in question_lower for word in ['facility', 'infrastructure', 'building', 'campus']):
            # Look for facility content
            facility_info = [line for line in comprehensive_data.split('\n') if any(word in line.lower() for word in ['facility', 'infrastructure', 'building', 'campus', 'lab', 'library'])]
            if facility_info:
                return f"Here's facility information I found:\n\n" + '\n'.join(facility_info[:5]) + f"\n\nFull information:\n{comprehensive_data}"
            else:
                return f"Here's the general information available:\n\n{comprehensive_data}\n\nFor specific facility details, you may want to visit their website directly."
        
        else:
            # General response with full data
            return f"Based on the analyzed websites, here's the relevant information:\n\n{comprehensive_data}\n\nIs there anything specific you'd like to know more about?"
    
    else:
        return f"I have access to {get_database_count()} analyzed websites, but I couldn't find specific information about '{question}'. Try asking about topics like schools, companies, or specific websites that might have been analyzed. You can also try: 'search [keyword]' or 'analysis stats'."

# Removed smart_search_query - AI now handles all responses naturally

def process_query(user_input):
    """Process user query and return appropriate response"""
    query = user_input.lower().strip()
    
    # Exit queries (handle first to avoid AI processing)
    if any(word in query for word in ["bye", "exit", "quit", "stop", "goodbye"]):
        return "Goodbye! Thanks for chatting!"
    
    # Website analysis specific queries
    if any(word in query for word in ["analyze", "analysis", "website", "site"]):
        if "stats" in query or "statistics" in query:
            return get_analysis_stats()
        elif "search" in query or "find" in query:
            words = user_input.split()
            search_terms = [w for w in words if w.lower() not in ["search", "find", "website", "analysis"]]
            if search_terms:
                return search_database(" ".join(search_terms))
            else:
                return "Please specify what to search for in analyzed websites."
        elif any(domain in query for domain in [".com", ".org", ".net", "http", "www"]):
            # Extract potential URL/domain from query
            words = user_input.split()
            url_candidates = [w for w in words if any(d in w for d in [".com", ".org", ".net", "http", "www"])]
            if url_candidates:
                return get_website_analysis(url_candidates[0])
    
    # Database-related queries
    elif any(word in query for word in ["database", "db", "urls", "links", "stored", "websites", "scanned"]):
        if "count" in query or "how many" in query:
            return get_analysis_stats()
        elif "latest" in query or "recent" in query:
            return get_latest_urls()
        elif any(word in query for word in ["all", "list", "show", "what are"]):
            return get_all_websites()
        elif "search" in query:
            words = user_input.split()
            if len(words) > 1:
                search_term = " ".join(words[1:]) if words[0].lower() == "search" else words[-1]
                return search_database(search_term)
            else:
                return "Please specify what to search for. Example: 'search python'"
        else:
            return get_analysis_stats()
    
    # Direct search queries
    elif query.startswith("search "):
        search_term = user_input[7:].strip()
        if search_term:
            return search_database(search_term)
        else:
            return "Please specify what to search for."
    
    # Help queries
    elif any(word in query for word in ["help", "what can you do", "commands"]):
        return f"""I can help you with:
• Any general questions - ask me anything!
• Website analysis queries: "analysis stats", "search [topic]", "analyze [domain]"
• Database queries: "how many websites", "show latest", "search [term]"
• Programming, science, history, current events, and more!

Current database: {get_database_count()} analyzed websites
Feel free to ask any question - I'm here to help!"""
    
    # Check for pricing questions specifically before AI processing
    elif any(word in query for word in ['pricing', 'price', 'cost', 'fee', 'plan', 'subscription', 'payment', 'charges', 'rates']):
        print(f"Pricing question detected: {user_input}")
        return get_ai_response_with_context(user_input)
    
    # For ALL other questions, use AI with database context
    else:
        return get_ai_response_with_context(user_input)

def main():
    """Main chatbot loop"""
    print("AI-Powered Website Analysis Chatbot")
    print("=" * 55)
    print("Hello! I'm your intelligent assistant with access to analyzed website data!")
    print("I can help with general questions AND provide insights from our website analysis.")
    print("")
    print("Website Analysis Features:")
    print("• Search analyzed websites: 'search [topic]'")
    print("• Get analysis stats: 'analysis stats'")
    print("• Find specific sites: 'analyze [domain]'")
    print("")
    print(f"Database status: {get_database_count()} websites analyzed")
    print("Ask me anything - from general questions to website insights!")
    print("Type 'help' for more examples or 'quit' to exit")
    print("=" * 55)
    
    while True:
        try:
            user_input = input("\n You: ").strip()
            
            if not user_input:
                continue
                
            if user_input.lower() in ['quit', 'exit', 'bye', 'stop']:
                print("\nBot: Goodbye! Thanks for chatting!")
                break
            
            response = process_query(user_input)
            print(f"\nBot: {response}")
            
        except KeyboardInterrupt:
            print("\n\nBot: Goodbye! Thanks for chatting!")
            break
        except Exception as e:
            print(f"\nBot: Sorry, I encountered an error: {str(e)}")

if __name__ == "__main__":
    main()