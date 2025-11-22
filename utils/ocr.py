import requests
import mimetypes
import os

# Ideally, store this in an environment variable, but hardcoded is fine for now
API_KEY = "K81230278788957"

def extract_text(image_path):
    """
    Uploads an image to OCR.space API and returns the extracted text.
    """
    url = "https://api.ocr.space/parse/image"

    # Check if file exists
    if not os.path.exists(image_path):
        return f"Error: File not found at {image_path}"

    # Detect MIME type
    mime_type = mimetypes.guess_type(image_path)[0] or 'application/octet-stream'

    try:
        with open(image_path, 'rb') as f:
            files = {
                'file': (os.path.basename(image_path), f, mime_type)
            }

            payload = {
                'apikey': API_KEY,
                'language': 'eng',
                'scale': True,
                'isOverlayRequired': False,
                'OCREngine': 2
            }

            response = requests.post(url, files=files, data=payload)
            
            # Check if request was successful (e.g., no internet error)
            response.raise_for_status()

        result = response.json()

        # Check for API Errors
        if "ErrorMessage" in result and result["ErrorMessage"]:
            return f"OCR Error: {result['ErrorMessage']}"

        if "ParsedResults" not in result or not result["ParsedResults"]:
            return f"OCR Error: Invalid API response format.\nResponse: {result}"

        parsed_text = result["ParsedResults"][0].get("ParsedText", "")

        if not parsed_text.strip():
            return "No Text Found in Image"

        return parsed_text

    except requests.exceptions.RequestException as e:
        return f"OCR Network Error: {e}"
    except Exception as e:
        return f"OCR Unexpected Error: {e}"