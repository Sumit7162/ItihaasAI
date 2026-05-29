import json
import os

with open('colab_gpu_setup.ipynb', 'r', encoding='utf-8') as f:
    data = json.load(f)

new_source = [
    "import os\n",
    "import zipfile\n",
    "try:\n",
    "    from google.colab import files\n",
    "except ImportError:\n",
    "    pass\n",
    "\n",
    "BACKEND_DIR = '/content/backend'\n",
    "\n",
    "if not os.path.exists(BACKEND_DIR):\n",
    "    print('📂 Please upload the \\'backend.zip\\' file that was generated locally.')\n",
    "    uploaded = files.upload()\n",
    "    \n",
    "    zip_name = list(uploaded.keys())[0]\n",
    "    print(f'\\n📦 Extracting {zip_name}...')\n",
    "    \n",
    "    with zipfile.ZipFile(zip_name, 'r') as zip_ref:\n",
    "        zip_ref.extractall('/content/')\n",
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
    "!ls -la"
]

for cell in data['cells']:
    if cell['cell_type'] == 'code':
        # Find the cloning cell (it has REPO_URL in it)
        if any('REPO_URL' in line for line in cell['source']):
            cell['source'] = new_source

with open('colab_gpu_setup.ipynb', 'w', encoding='utf-8') as f:
    json.dump(data, f, indent=1)
