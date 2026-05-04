import io
import base64
import os
from fastapi import UploadFile
import pandas as pd
import fitz  # PyMuPDF
from docx import Document
from groq import Groq

def encode_image_from_bytes(image_bytes: bytes) -> str:
    return base64.b64encode(image_bytes).decode('utf-8')

def extract_text_from_pdf(file_bytes: bytes) -> str:
    doc = fitz.open(stream=file_bytes, filetype="pdf")
    text = ""
    # Check if text is dense enough
    for page in doc:
        page_text = page.get_text()
        text += page_text + "\n"
        
    if len(text.strip()) < 50 and len(doc) > 0:
        # Likely scanned PDF, fallback to Vision OCR
        text = ""
        client = Groq()
        for page in doc:
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
            img_bytes = pix.tobytes("jpeg")
            base64_image = encode_image_from_bytes(img_bytes)
            
            prompt = "Extract all text from this page. Keep the formatting as close to the original as possible. Only output the text."
            try:
                chat_completion = client.chat.completions.create(
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": prompt},
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:image/jpeg;base64,{base64_image}",
                                    },
                                },
                            ],
                        }
                    ],
                    model="meta-llama/llama-4-scout-17b-16e-instruct",
                    temperature=0.0,
                )
                text += chat_completion.choices[0].message.content + "\n"
            except Exception as e:
                print(f"Error OCRing PDF page: {e}")
                
    return text

def extract_text_from_docx(file_bytes: bytes) -> str:
    doc = Document(io.BytesIO(file_bytes))
    return "\n".join([para.text for para in doc.paragraphs])

def extract_text_from_excel(file_bytes: bytes) -> str:
    df_dict = pd.read_excel(io.BytesIO(file_bytes), sheet_name=None)
    text = ""
    for sheet_name, df in df_dict.items():
        text += f"--- Sheet: {sheet_name} ---\n"
        text += df.to_markdown() + "\n\n"
    return text

def extract_text_from_image(file_bytes: bytes) -> str:
    base64_image = encode_image_from_bytes(file_bytes)
    client = Groq()
    prompt = "Extract all text from this image. Keep the formatting as close to the original as possible. Only output the extracted text."
    
    try:
        chat_completion = client.chat.completions.create(
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}",
                            },
                        },
                    ],
                }
            ],
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            temperature=0.0,
        )
        return chat_completion.choices[0].message.content
    except Exception as e:
        print(f"Error OCRing Image: {e}")
        return ""

async def parse_document(file: UploadFile) -> str:
    file_bytes = await file.read()
    filename = file.filename.lower()
    
    if filename.endswith(".pdf"):
        return extract_text_from_pdf(file_bytes)
    elif filename.endswith(".docx"):
        return extract_text_from_docx(file_bytes)
    elif filename.endswith(".xlsx") or filename.endswith(".xls"):
        return extract_text_from_excel(file_bytes)
    elif filename.endswith(".csv"):
        df = pd.read_csv(io.BytesIO(file_bytes))
        return df.to_markdown()
    elif filename.endswith((".png", ".jpg", ".jpeg")):
        return extract_text_from_image(file_bytes)
    elif filename.endswith(".txt"):
        return file_bytes.decode('utf-8')
    else:
        # Try to decode as text as fallback
        try:
            return file_bytes.decode('utf-8')
        except:
            return f"Unsupported file format: {filename}"
