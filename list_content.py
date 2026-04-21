import os

SCRIPT_NAME = "list_content.py"
OUTPUT_FILE = "list_content_output.txt"

# Existing set of files to ignore
IGNORE_FILES = {SCRIPT_NAME, OUTPUT_FILE}

# Additional files to be ignored
EXCEPTION_FILES = {"another_file_to_ignore.py", "list_content.py", "no_data_requests.txt", "notes.txt", "ozon_categories.txt",
"script_log.txt", "wb_categories.txt", "ym_categories.txt", ".env", "main.py"}

# Update IGNORE_FILES with the additional exceptions
IGNORE_FILES.update(EXCEPTION_FILES)


def write_directory_structure_and_content(output_handle, start_path="."):
    for root, dirs, files in os.walk(start_path):
        # Calculate indentation level based on directory depth
        level = root.count(os.sep)
        indent = " " * (4 * level)
        
        # Write directory name
        if root == ".":
            output_handle.write(f"{os.path.basename(os.path.abspath(root))}/\n")
        else:
            output_handle.write(f"{indent}{os.path.basename(root)}/\n")
        
        # Prepare file indentation
        file_indent = " " * (4 * (level + 1))
        
        for f in files:
            if f in IGNORE_FILES:
                continue
            
            # Write file name
            output_handle.write(f"{file_indent}{f}\n")
            
            # Attempt to read and write file content
            file_path = os.path.join(root, f)
            try:
                with open(file_path, "r", encoding="utf-8") as file_handle:
                    content = file_handle.read()
            except:
                # If we can't read it as text, skip content
                continue
            
            # Write file content under the file name
            output_handle.write(f"{file_indent}--- BEGIN CONTENT ---\n")
            for line in content.split('\n'):
                output_handle.write(f"{file_indent}{line}\n")
            output_handle.write(f"{file_indent}--- END CONTENT ---\n")

if __name__ == "__main__":
    with open(OUTPUT_FILE, "w", encoding="utf-8") as out:
        write_directory_structure_and_content(out, ".")

