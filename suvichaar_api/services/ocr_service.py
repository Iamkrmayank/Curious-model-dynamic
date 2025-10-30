"""OCR service using Azure Document Intelligence."""
from typing import List, Optional, Tuple
import time

import requests

from suvichaar_api.config import AZURE_DI_ENDPOINT, AZURE_DI_KEY


def ocr_read_any(bytes_blob: bytes) -> Tuple[str, Optional[str]]:
    """
    Uses Azure Document Intelligence REST API 'prebuilt-read' to extract text for images or PDFs.
    Returns: (extracted_text, error_message)
    
    Uses REST API directly to avoid SDK version compatibility issues.
    """
    if not (AZURE_DI_ENDPOINT and AZURE_DI_KEY):
        return "", "Azure Document Intelligence credentials not configured. Check AZURE_DI_ENDPOINT and AZURE_DI_KEY in .env"
    
    if not bytes_blob or len(bytes_blob) == 0:
        return "", "Empty file provided"
    
    try:
        endpoint = AZURE_DI_ENDPOINT.rstrip("/")
        if not endpoint.endswith("/documentintelligence"):
            endpoint = endpoint.rstrip("/") + "/documentintelligence"
        
        # Step 1: Start analysis
        analyze_url = f"{endpoint}/documentModels/prebuilt-read:analyze?api-version=2024-02-29-preview"
        headers = {
            "Ocp-Apim-Subscription-Key": AZURE_DI_KEY,
            "Content-Type": "application/octet-stream"
        }
        
        response = requests.post(
            analyze_url,
            headers=headers,
            data=bytes_blob,
            timeout=60
        )
        
        if response.status_code not in (202, 200):
            return "", f"Azure API error {response.status_code}: {response.text[:200]}"
        
        # Get operation location
        operation_location = response.headers.get("Operation-Location")
        if not operation_location:
            return "", "No Operation-Location header in response"
        
        # Step 2: Poll for results
        max_attempts = 60
        for attempt in range(max_attempts):
            result_response = requests.get(
                operation_location,
                headers={"Ocp-Apim-Subscription-Key": AZURE_DI_KEY},
                timeout=30
            )
            
            if result_response.status_code != 200:
                return "", f"Failed to get analysis result: {result_response.status_code}"
            
            result_data = result_response.json()
            status = result_data.get("status", "").lower()
            
            if status == "succeeded":
                # Extract text from result
                parts = []
                
                # Try pages first
                pages = result_data.get("analyzeResult", {}).get("pages", [])
                if pages:
                    for i, page in enumerate(pages, 1):
                        lines = []
                        for line in page.get("lines", []):
                            content = line.get("content", "")
                            if content:
                                lines.append(content)
                        page_txt = "\n".join(lines).strip()
                        if page_txt:
                            parts.append(f"[[PAGE {i}]]\n{page_txt}")
                
                # Fallback to paragraphs
                if not parts:
                    paragraphs = result_data.get("analyzeResult", {}).get("paragraphs", [])
                    if paragraphs:
                        para_texts = [p.get("content", "") for p in paragraphs if p.get("content")]
                        if para_texts:
                            parts.append("[[PAGE 1]]\n" + "\n".join(para_texts))
                
                # Last resort: content field
                if not parts:
                    content = result_data.get("analyzeResult", {}).get("content", "")
                    if content:
                        parts.append("[[PAGE 1]]\n" + content)
                
                text = "\n\n".join(parts).strip()
                if not text:
                    return "", "OCR returned no text content. The document might be empty, unreadable, or in a format not supported."
                return text, None
            
            elif status == "failed":
                error_detail = result_data.get("error", {}).get("message", "Unknown error")
                return "", f"Analysis failed: {error_detail}"
            
            # Still processing, wait and retry
            time.sleep(2)
        
        return "", "Analysis timed out after waiting too long"
    
    except requests.exceptions.Timeout:
        return "", "Request to Azure Document Intelligence timed out"
    except requests.exceptions.RequestException as e:
        return "", f"Network error: {str(e)}"
    except Exception as e:
        return "", f"OCR processing failed: {str(e)}"


def ocr_many(file_contents: List[tuple]) -> Tuple[str, List[str]]:
    """
    Process multiple files.
    Args:
        file_contents: List of (filename, bytes) tuples
    Returns:
        (extracted_text, error_messages) tuple
    """
    chunks = []
    errors = []
    for i, (filename, content) in enumerate(file_contents, start=1):
        text, error = ocr_read_any(content)
        if error:
            errors.append(f"File {i} ({filename}): {error}")
        if text:
            chunks.append(f"[[FILE {i}: {filename}]]\n{text}")
    return "\n\n".join(chunks).strip(), errors
