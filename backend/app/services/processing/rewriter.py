import json
import logging
from typing import Optional

try:
    from google import genai
    from google.genai import types
except Exception as e:  # pragma: no cover - import guard for environments without package
    genai = None
    types = None

from app.core.config import settings

logger = logging.getLogger(__name__)

_genai_client: Optional[object] = None


def _initialize_gemini_client():
    """Initialize Gemini client with proper error handling and logging."""
    global _genai_client
    
    if _genai_client is not None:
        return _genai_client
    
    if not genai:
        logger.error("google-genai package not installed. Install with: pip install google-genai")
        return None
    
    if not settings.GEMINI_API_KEY or settings.GEMINI_API_KEY == "dummy-gemini-key":
        logger.error(
            "GEMINI_API_KEY not configured. "
            "Set GEMINI_API_KEY in backend/.env file. "
            "Get key from: https://aistudio.google.com/"
        )
        return None
    
    try:
        _genai_client = genai.Client(api_key=settings.GEMINI_API_KEY)
        logger.info("✓ Gemini client initialized successfully")
        return _genai_client
    except Exception as e:
        logger.error(f"Failed to initialize Gemini client: {str(e)}")
        return None


def rewrite_video_metadata(
    title: str,
    description: str,
    tags: Optional[list] = None,
    channel_handle: Optional[str] = None,
    allowed_domains: Optional[list] = None
) -> dict:
    """
    Rewrite video metadata using Gemini AI with channel customization.
    
    Args:
        title: Original video title
        description: Original video description
        tags: Existing tags to preserve
        channel_handle: Channel handle to add to metadata (e.g., "@MyChannel")
        allowed_domains: List of allowed domains for links (whitelist)
    
    Returns:
        Dictionary with optimized title, description, and tags
    
    Raises:
        RuntimeError: If Gemini client is not configured
        ValueError: If metadata rewriting fails
    """
    # Validate and sanitize inputs
    clean_title = (title or "").strip()
    clean_desc = (description or "").strip()
    existing_tags = tags or []
    
    if not clean_title:
        raise ValueError("Title cannot be empty")
    if not clean_desc:
        raise ValueError("Description cannot be empty")
    
    # Use configured values
    channel = channel_handle or settings.DEFAULT_CHANNEL_HANDLE
    allowed_domains = allowed_domains or settings.ALLOWED_DOMAINS or []
    
    # Build domain whitelist hint for the prompt
    domain_hint = ""
    if allowed_domains:
        domain_hint = f"\nOnly include links from these approved domains: {', '.join(allowed_domains)}"
    
    channel_hint = ""
    if channel:
        channel_hint = f"\nAlways include the channel handle '{channel}' in the description."
    
    prompt = f"""You are an expert YouTube SEO specialist specializing in high-quality, authentic content.
Your task is to rewrite video metadata to maximize visibility while maintaining authenticity.

CRITICAL RULES:
1. Do NOT use clickbait or misleading titles
2. Keep title under 100 characters and compelling
3. Description should be engaging and informative, under 5000 characters
4. Tags should be relevant and specific, combined total under 500 characters
5. Do NOT add unrelated content or links
6. Preserve the original message and intent
7. Focus on quality over quantity{domain_hint}{channel_hint}

Original Title: {clean_title}
Original Description: {clean_desc}
Existing Tags: {', '.join(existing_tags) if existing_tags else 'None'}

Respond STRICTLY in the following JSON format without any markdown wrappers or code blocks:
{{
    "title": "Optimized Title",
    "description": "Optimized Description with proper formatting",
    "tags": ["tag1", "tag2", "tag3"]
}}
"""
    
    client = _initialize_gemini_client()
    
    try:
        if not client:
            raise RuntimeError(
                "Gemini client is not configured. "
                "Set GEMINI_API_KEY in backend/.env and ensure google-genai is installed."
            )

        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        
        text = (response.text or "").strip()
        if not text:
            raise ValueError("AI returned empty response")
        
        # Remove markdown code blocks if present
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        text = text.strip()
        
        parsed_json = json.loads(text)
        
        # Strict validation
        if not isinstance(parsed_json.get("title"), str):
            raise ValueError("AI returned invalid title field (not a string)")
        if not isinstance(parsed_json.get("description"), str):
            raise ValueError("AI returned invalid description field (not a string)")
        if not isinstance(parsed_json.get("tags"), list):
            raise ValueError("AI returned invalid tags field (not a list)")
        
        for tag in parsed_json.get("tags", []):
            if not isinstance(tag, str):
                raise ValueError(f"AI returned non-string tag: {tag}")
        
        optimized_title = parsed_json["title"][:100].strip()
        optimized_desc = parsed_json["description"][:5000].strip()
        optimized_tags = [tag.strip() for tag in parsed_json["tags"] if tag.strip()]
        
        # Validate optimized content
        if not optimized_title:
            raise ValueError("Generated title is empty after processing")
        if not optimized_desc:
            raise ValueError("Generated description is empty after processing")
        
        logger.info(f"✓ Metadata rewritten successfully: {optimized_title[:50]}...")
        
        return {
            "title": optimized_title,
            "description": optimized_desc,
            "tags": optimized_tags
        }
    
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse AI response as JSON: {str(e)}")
        raise ValueError(f"AI returned malformed JSON: {str(e)}")
    except ValueError as ve:
        logger.error(f"Validation error: {str(ve)}")
        raise ValueError(str(ve))
    except Exception as e:
        logger.error(f"Gemini API error: {str(e)}")
        raise RuntimeError(f"AI Service Error: {str(e)}")

