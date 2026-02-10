#!/usr/bin/env python3
"""
Test script to verify filename and extension extraction functionality
"""

from services.qdrant_service import extract_filename_and_extension

# Mock chunk data with different file extensions
test_cases = [
    {
        "name": "PDF file",
        "source_path": "app/data/b4c3c5b9-e621-4023-a229-431350895d6b/1372001500005857_inderjeet_singh.pdf",
        "expected_filename": "1372001500005857_inderjeet_singh",
        "expected_extension": "pdf"
    },
    {
        "name": "TXT file",
        "source_path": "data/notes.txt",
        "expected_filename": "notes",
        "expected_extension": "txt"
    },
    {
        "name": "DOCX file",
        "source_path": "app/data/case123/document_v2.final.docx",
        "expected_filename": "document_v2.final",
        "expected_extension": "docx"
    },
    {
        "name": "No extension",
        "source_path": "data/readme",
        "expected_filename": "readme",
        "expected_extension": "pdf"  # Default to pdf
    },
    {
        "name": "Multiple dots in filename",
        "source_path": "data/config.backup.2023.json",
        "expected_filename": "config.backup.2023",
        "expected_extension": "json"
    }
]

class MockPoint:
    def __init__(self, payload):
        self.payload = payload

# Test each case
for test_case in test_cases:
    mock_chunks = [
        {
            "payload": {
                "metadata": {
                    "source_path": test_case["source_path"]
                },
                "file_id": "test-file-id"
            }
        }
    ]
    
    mock_points = [MockPoint(chunk["payload"]) for chunk in mock_chunks]
    extracted_filename, extracted_extension = extract_filename_and_extension(mock_points)
    
    print(f"Test: {test_case['name']}")
    print(f"  Source path: {test_case['source_path']}")
    print(f"  Expected filename: {test_case['expected_filename']}")
    print(f"  Got filename: {extracted_filename}")
    print(f"  Expected extension: {test_case['expected_extension']}")
    print(f"  Got extension: {extracted_extension}")
    
    filename_match = extracted_filename == test_case['expected_filename']
    extension_match = extracted_extension == test_case['expected_extension']
    print(f"  Result: {'✓ PASS' if filename_match and extension_match else '✗ FAIL'}")
    print()

# Test filename generation for different extensions
from services.pdf_service import generate_translated_filename

test_files = [
    ("1372001500005857_inderjeet_singh", "pdf"),
    ("notes", "txt"),
    ("document_v2.final", "docx"),
]

print("Filename Generation Tests:")
for filename, extension in test_files:
    generated_name = generate_translated_filename(filename, extension)
    expected_name = f"{filename}_translated.{extension}"
    print(f"  Input: {filename}, {extension}")
    print(f"  Expected: {expected_name}")
    print(f"  Got: {generated_name}")
    print(f"  Result: {'✓ PASS' if generated_name == expected_name else '✗ FAIL'}")
    print()
