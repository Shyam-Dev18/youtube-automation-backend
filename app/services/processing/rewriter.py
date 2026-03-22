import json
import google.generativeai as genai
from app.core.config import settings

if settings.GEMINI_API_KEY and settings.GEMINI_API_KEY != "dummy-gemini-key":
    genai.configure(api_key=settings.GEMINI_API_KEY)

def rewrite_video_metadata(title: str, description: str) -> dict:
    clean_title = title.strip() if title else ""
    clean_desc = description.strip() if description else ""
    
    prompt = f"""
You are an expert YouTube SEO specialist. Rewrite the following video metadata to maximize click-through rate and search visibility.
Do not use clickbait, but make it engaging.
Extract optimal SEO tags as well.
Ensure title is under 100 characters.
Ensure description is engaging and under 5000 characters.
Limit tags to a maximum of 500 characters total combined.

Original Title: {clean_title}
Original Description: {clean_desc}

Respond STRICTLY in the following JSON format without any markdown wrappers or code blocks. Do not add anything else.
{{
    "title": "Optimized Title Here",
    "description": "Optimized Description Here",
    "tags": ["tag1", "tag2", "tag3"]
}}
"""
    
    try:
        model = genai.GenerativeModel('gemini-1.5-flash')
        response = model.generate_content(prompt)
        text = response.text.strip()
        
        # Strip potential markdown code blocks
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
            
        parsed_json = json.loads(text.strip())
        
        # Strict validation
        if not isinstance(parsed_json.get("title"), str) or not isinstance(parsed_json.get("description"), str) or not isinstance(parsed_json.get("tags"), list):
            raise ValueError("AI returned invalid typed fields")
            
        for tag in parsed_json.get("tags", []):
            if not isinstance(tag, str):
                raise ValueError("AI returned non-string tag")
        
        return {
            "title": parsed_json["title"][:100],
            "description": parsed_json["description"][:5000],
            "tags": parsed_json["tags"]
        }
    except json.JSONDecodeError:
        raise ValueError("AI returned malformed JSON")
    except ValueError as ve:
        raise ValueError(str(ve))
    except Exception as e:
        raise RuntimeError(f"AI Service Error: {str(e)}")
