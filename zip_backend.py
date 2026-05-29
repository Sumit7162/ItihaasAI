import os
import zipfile

def zip_dir(dir_path, zip_path, ignore_dirs):
    print(f"Creating {zip_path}...")
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(dir_path):
            # Modifying dirs in-place to skip ignored directories
            dirs[:] = [d for d in dirs if d not in ignore_dirs and not d.startswith('.')]
            
            for file in files:
                if file.endswith('.pyc') or file.startswith('.'):
                    continue
                    
                file_path = os.path.join(root, file)
                # The archive root should contain the 'backend' folder
                arcname = os.path.relpath(file_path, os.path.dirname(dir_path))
                zipf.write(file_path, arcname)
    print("Done!")

if __name__ == '__main__':
    backend_dir = 'backend'
    zip_file = 'backend.zip'
    ignore = {'venv', 'model_cache', '__pycache__', 'node_modules', '.git', 'faiss_index'}
    
    zip_dir(backend_dir, zip_file, ignore)
