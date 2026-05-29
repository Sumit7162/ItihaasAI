import json
import os

os.makedirs('kaggle', exist_ok=True)

with open('colab_gpu_setup.ipynb', 'r', encoding='utf-8') as f:
    data = json.load(f)

for cell in data['cells']:
    if cell['cell_type'] == 'markdown':
        # Replace text
        cell['source'] = [line.replace('Colab', 'Kaggle').replace('colab', 'kaggle') for line in cell['source']]
    elif cell['cell_type'] == 'code':
        # Replace paths
        source = []
        for line in cell['source']:
            line = line.replace('/content/', '/kaggle/working/')
            source.append(line)
            
        # specifically fix the upload cell logic for Kaggle
        if any('BACKEND_DIR = \'/kaggle/working/backend\'' in line for line in source):
            source = [
                "import os\n",
                "import zipfile\n",
                "\n",
                "BACKEND_DIR = '/kaggle/working/backend'\n",
                "ZIP_PATH = '/kaggle/working/backend.zip'\n",
                "\n",
                "if not os.path.exists(BACKEND_DIR):\n",
                "    if not os.path.exists(ZIP_PATH):\n",
                "        print('⚠️ backend.zip not found!')\n",
                "        print('👉 Please use the \"Data\" tab on the right sidebar in Kaggle -> \"Upload Data\" -> \"New Dataset\" to upload backend.zip')\n",
                "        print('👉 If uploaded as a dataset, update ZIP_PATH to /kaggle/input/dataset-name/backend.zip')\n",
                "        print('👉 OR directly click the Upload icon in the /kaggle/working/ folder in the right sidebar.')\n",
                "        raise FileNotFoundError('backend.zip missing')\n",
                "    \n",
                "    print(f'\\n📦 Extracting backend.zip...')\n",
                "    with zipfile.ZipFile(ZIP_PATH, 'r') as zip_ref:\n",
                "        zip_ref.extractall('/kaggle/working/')\n",
                "        \n",
                "    print('✅ Extraction complete!')\n",
                "else:\n",
                "    print('📁 Backend folder already exists.')\n",
                "\n",
                "os.chdir(BACKEND_DIR)\n",
                "\n",
                "# Create necessary directories\n",
                "os.makedirs('model_cache', exist_ok=True)\n",
                "os.makedirs('faiss_index', exist_ok=True)\n",
                "os.makedirs('data/history_docs', exist_ok=True)\n",
                "\n",
                "print(f'\\n✅ Project set up at: {BACKEND_DIR}')\n",
                "print('📂 Contents:')\n",
                "!ls -la\n"
            ]
            
        cell['source'] = source

with open('../kaggle_gpu_setup.ipynb', 'w', encoding='utf-8') as f:
    json.dump(data, f, indent=1)

print('✅ kaggle_gpu_setup.ipynb generated successfully!')
