import base64
import fitz  # PyMuPDF
from langchain_core.messages import HumanMessage
from services.llm import get_llm

def extract_text_from_document(base64_data: str, mime_type: str = "image/jpeg") -> str:
    """
    Extracts text from a base64 encoded document using the Vision capabilities of the configured LLM.
    If the document is a PDF, it converts the pages into images first.
    """
    llm = get_llm()
    prompt = (
        "You are an expert OCR system. Extract all the text from this document exactly as it appears. "
        "Preserve the structure where possible. Do not include any explanations or markdown blocks in your response, "
        "just return the raw text."
    )
    
    content = [{"type": "text", "text": prompt}]
    
    if mime_type == "application/pdf":
        # Decode the base64 PDF
        pdf_bytes = base64.b64decode(base64_data)
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        
        # Convert each page to a PNG image
        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            pix = page.get_pixmap(dpi=150) # Use 150 DPI to keep size reasonable
            png_bytes = pix.tobytes("png")
            b64_img = base64.b64encode(png_bytes).decode('utf-8')
            
            content.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/png;base64,{b64_img}"},
            })
    else:
        # It's an image
        content.append({
            "type": "image_url",
            "image_url": {"url": f"data:{mime_type};base64,{base64_data}"},
        })
    
    message = HumanMessage(content=content)
    
    response = llm.invoke([message])
    return response.content
