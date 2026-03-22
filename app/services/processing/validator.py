from typing import List

def validate_youtube_metadata(title: str = None, description: str = None, tags: List[str] = None):
    errors = []
    
    if title and len(title) > 100:
        errors.append("Title exceeds maximum length of 100 characters.")
        
    if description and len(description) > 5000:
        errors.append("Description exceeds maximum length of 5000 characters.")
        
    if tags:
        # YouTube limit: 500 characters max for all tags combined
        total_length = sum(len(tag) for tag in tags) + len(tags) - 1 # including comma separators
        if total_length > 500:
            errors.append("Tags exceed total maximum length of 500 characters.")
            
    return errors
