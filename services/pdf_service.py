from typing import List, Dict
from pathlib import Path
from reportlab.lib.pagesizes import letter #type:ignore
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer #type:ignore
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle #type:ignore
from reportlab.lib.units import inch #type:ignore
from reportlab.lib.enums import TA_JUSTIFY #type:ignore
from schemas.models import TranslatedChunk
from utils.config import BASE_OUTPUT_DIR
from utils.logger import logger


def sanitize_text_for_pdf(text: str) -> str:
    return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def create_pdf_styles() -> Dict[str, ParagraphStyle]:
    base_styles = getSampleStyleSheet()
   
    return {
        'chunk_content': ParagraphStyle(
            'ChunkStyle',
            parent=base_styles['Normal'],
            fontSize=11,
            leading=14,
            alignment=TA_JUSTIFY,
            spaceAfter=12,
        ),
        'chunk_header': ParagraphStyle(
            'ChunkHeader',
            parent=base_styles['Heading3'],
            fontSize=10,
            textColor='gray',
            spaceAfter=6,
        ),
        'title': base_styles['Title'],
        'normal': base_styles['Normal']
    }


def build_pdf_content(
    case_id: str,
    file_id: str,
    target_lang: str,
    translated_chunks: List[TranslatedChunk],
    styles: Dict[str, ParagraphStyle]
) -> List:
    story = []
   
    title = Paragraph(f"Translated Document: {file_id}", styles['title'])
    story.append(title)
    story.append(Spacer(1, 0.2 * inch))
   
    metadata = Paragraph(
        f"<b>Case ID:</b> {case_id}<br/>"
        f"<b>File ID:</b> {file_id}<br/>"
        f"<b>Target Language:</b> {target_lang}<br/>"
        f"<b>Total Chunks:</b> {len(translated_chunks)}",
        styles['normal']
    )
    story.append(metadata)
    story.append(Spacer(1, 0.3 * inch))
   
    for chunk in translated_chunks:
        logger.info(f"Adding chunk {chunk.chunk_index} to PDF")
        logger.info(f"Chunk {chunk.chunk_index} text: '{chunk.translated_text[:200]}...'")
       
        header = Paragraph(f"Chunk {chunk.chunk_index}", styles['chunk_header'])
        story.append(header)
       
        sanitized_text = sanitize_text_for_pdf(chunk.translated_text)
        logger.info(f"Sanitized text: '{sanitized_text[:200]}...'")
       
        content = Paragraph(sanitized_text, styles['chunk_content'])
        story.append(content)
        story.append(Spacer(1, 0.15 * inch))
   
    return story


def generate_translated_filename(original_filename: str, file_extension: str) -> str:
    return f"{original_filename}_translated.{file_extension}"


def create_translated_file(
    case_id: str,
    file_id: str,
    original_filename: str,
    file_extension: str,
    target_lang: str,
    translated_chunks: List[TranslatedChunk]
) -> str:
    logger.info(f"Creating {file_extension.upper()} file with {len(translated_chunks)} translated chunks")
   
    output_dir = BASE_OUTPUT_DIR / case_id
    output_dir.mkdir(parents=True, exist_ok=True)
   
    filename = generate_translated_filename(original_filename, file_extension)
    file_path = output_dir / filename
   
    if file_extension == "txt":
        # Create TXT file
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(f"Translated Document: {file_id}\n")
            f.write(f"Case ID: {case_id}\n")
            f.write(f"File ID: {file_id}\n")
            f.write(f"Target Language: {target_lang}\n")
            f.write(f"Total Chunks: {len(translated_chunks)}\n")
            f.write("=" * 80 + "\n\n")
            
            for chunk in translated_chunks:
                f.write(f"Chunk {chunk.chunk_index}\n")
                f.write("-" * 40 + "\n")
                f.write(chunk.translated_text)
                f.write("\n\n")
        
        logger.info(f"TXT file created successfully: {file_path}")
    else:
        # Create PDF file (default behavior)
        doc = SimpleDocTemplate(
            str(file_path),
            pagesize=letter,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=18,
        )
        
        styles = create_pdf_styles()
        story = build_pdf_content(case_id, file_id, target_lang, translated_chunks, styles)
        
        doc.build(story)
        logger.info(f"PDF created successfully: {file_path}")
   
    return str(file_path)