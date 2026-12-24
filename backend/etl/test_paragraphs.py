import os
from docx import Document

def test_paragraphs():
    search_root = r'ur-health-monitor\data\raw'
    found_file = None
    for root, dirs, files in os.walk(search_root):
        for file in files:
            if file.endswith('.docx'):
                found_file = os.path.join(root, file)
                break
        if found_file: break

    if not found_file:
        print(f"Error: No .docx files found in {search_root}")
        return

    print(f"Found file: {found_file}")
    try:
        doc = Document(found_file)
        print(f"Total paragraphs: {len(doc.paragraphs)}")
        print("\n--- Paragraphs Content ---")
        for i, p in enumerate(doc.paragraphs):
            text = p.text.strip()
            if text:
                print(f'{i}: {text}')
    except Exception as e:
        print(f"Error: {e}")

if __name__ == '__main__':
    test_paragraphs()
