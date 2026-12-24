import os
import sys
from docx import Document

def find_and_test():
    # We will search for the file to avoid hardcoding broken paths
    search_root = r'ur-health-monitor\data\raw'
    target_filename = '���� 5.docx' # This might still fail if the script itself can't handle it
    
    # Let's try to find any docx file in the raw directory to be safe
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
        print(f"Successfully opened: {found_file}")
        print(f"Paragraphs: {len(doc.paragraphs)}")
        print(f"Tables: {len(doc.tables)}")

        if len(doc.tables) > 0:
            print("\n--- Table 0 Preview ---")
            table = doc.tables[0]
            for i, row in enumerate(table.rows[:10]):
                cells = [cell.text.strip() for cell in row.cells]
                print(f"Row {i}: {cells}")
        else:
            print("No tables found.")
            
    except Exception as e:
        print(f"Failed to read document: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    find_and_test()
