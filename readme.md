# Local Search Engine with BM25 & RAG

A powerful local file search engine that uses **Elasticsearch** for BM25-based text retrieval and **Ollama (Llama 3.1)** for Retrieval-Augmented Generation (RAG). This application indexes your local documents (`.txt`, `.md`, `.pdf`) and allows you to ask questions about them using a local Large Language Model.

## Features
- **BM25 Search**: Optimized full-text search using Elasticsearch (no complex vector embeddings required).
- **RAG Capability**: Seamlessly passes search results as context to Llama 3.1 for natural language answers.
- **Multiformat Support**: Extracts text from Text, Markdown, and PDF files.
- **Folder Filtering**: Narrow down your searches to specific subdirectories.

---

## Prerequisites

### 1. Ollama Setup (LLM)
Ollama runs the Llama 3.1 model locally on your machine.
1.  **Download & Install**: Visit [ollama.com](https://ollama.com/) and download the Windows installer.
2.  **Pull the Model**: Open your terminal (PowerShell or Command Prompt) and run:
    ```powershell
    ollama pull llama3.1
    ```
3.  **Confirm Running**: Ensure the Ollama icon is visible in your system tray.

### 2. Elasticsearch Setup (Search Engine)
Elasticsearch handles the indexing and fast retrieval of your files.
1.  **Download**: Get the Elasticsearch 8.x Windows `.zip` or `.msi` from the [official download page](https://www.elastic.co/downloads/elasticsearch).
2.  **Run**: Extract the zip and run `bin\elasticsearch.bat`.
3.  **Access**: Verify it's running by visiting `http://127.0.0.1:9200` in your browser. (Note: This app is configured to use the non-secure `http` endpoint by default for local development).

---

## Installation

1.  **Clone or Download** this repository to your local machine.
2.  **Install Dependencies**: Navigate to the project folder in your terminal and run:
    ```powershell
    pip install -r requirements.txt
    ```

---

## How to Run

### 1. Configure the Target Folder
Open `app.py` and update the `PARENT_DIRECTORY` variable to point to the folder you want to index:
```python
PARENT_DIRECTORY = r"C:\path\to\your\documents"
```

### 2. Index Your Files
Before searching, you must crawl and index your documents into Elasticsearch:
```powershell
python app.py --index
```

### 3. Query the Engine
Once indexed, you can ask questions. The engine will retrieve the most relevant document chunks and Llama 3.1 will synthesize an answer:
```powershell
python app.py --query "What are the key findings in the financial report?"
```

**Optional: Filter by Folder**
You can narrow your search to a specific folder name within your indexed directory:
```powershell
python app.py --query "details about the project" --folder "Q3_Reports"
```

---

## Configuration Details
- **Default LLM**: `llama3.1` (via `OllamaLLM`)
- **Search Index**: `local_files_bm25`
- **Context limit**: Retains the top 5 matches with a 1500-character snippet each for the LLM.
