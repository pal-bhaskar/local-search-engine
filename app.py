import os
import argparse
from elasticsearch import Elasticsearch
from elasticsearch.exceptions import NotFoundError
from pypdf import PdfReader
from langchain_ollama import OllamaLLM
from langchain_core.prompts import PromptTemplate

# ==========================================
# CONFIGURATION
# ==========================================
PARENT_DIRECTORY = r"C:\Users\bhask\Dev\test" # Change this to your target folder
ES_HOST = "http://127.0.0.1:9200"
INDEX_NAME = "local_files_bm25"
LLM_MODEL = "llama3.1"

# Initialize Elasticsearch Client
es = Elasticsearch(ES_HOST)

# Initialize Llama 3 via Ollama
llm = OllamaLLM(model=LLM_MODEL, base_url="http://127.0.0.1:11434")

# ==========================================
# INDEXING LOGIC
# ==========================================
def create_index():
    """Creates an Elasticsearch index optimized for BM25 text search (no vectors)."""
    mapping = {
        "mappings": {
            "properties": {
                "file_name": {"type": "keyword"},
                "file_path": {"type": "keyword"},
                "folder_structure": {"type": "keyword"},
                "content": {"type": "text", "analyzer": "standard"}
            }
        }
    }
    
    try:
        if es.indices.exists(index=INDEX_NAME):
            print(f"Index '{INDEX_NAME}' already exists. Skipping creation.")
        else:
            es.indices.create(index=INDEX_NAME, body=mapping)
            print(f"Created index '{INDEX_NAME}'.")
    except Exception as e:
        print(f"Error creating index: {e}")

def extract_text(file_path):
    """Extracts text from .txt, .md, and .pdf files."""
    ext = os.path.splitext(file_path)[1].lower()
    text = ""
    
    try:
        if ext in ['.txt', '.md']:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                text = f.read()
        elif ext == '.pdf':
            reader = PdfReader(file_path)
            for page in reader.pages:
                extracted = page.extract_text()
                if extracted:
                    text += extracted + "\n"
    except Exception as e:
        print(f"Failed to read {file_path}: {e}")
        
    return text.strip()

def index_files():
    """Crawls the PARENT_DIRECTORY and indexes supported files into Elasticsearch."""
    print(f"Crawling directory: {PARENT_DIRECTORY}")
    create_index()
    
    indexed_count = 0
    for root, _, files in os.walk(PARENT_DIRECTORY):
        for file in files:
            if file.lower().endswith(('.txt', '.md', '.pdf')):
                file_path = os.path.join(root, file)
                
                # Normalize path for Windows to avoid JSON escaping issues with backslashes
                normalized_path = file_path.replace("\\", "/")
                folder_structure = root.replace("\\", "/")
                
                content = extract_text(file_path)
                if not content:
                    continue
                
                doc = {
                    "file_name": file,
                    "file_path": normalized_path,
                    "folder_structure": folder_structure,
                    "content": content
                }
                
                # Index document (using file_path as the unique ID to overwrite on updates)
                es.index(index=INDEX_NAME, id=normalized_path, document=doc)
                indexed_count += 1
                print(f"Indexed: {file}")
                
    print(f"Successfully indexed {indexed_count} files.")

# ==========================================
# SEARCH & LLM LOGIC
# ==========================================
def search_files(query, folder_filter=None, top_k=5):
    """Searches Elasticsearch using BM25 and an optional folder wildcard filter."""
    es_query = {
        "bool": {
            "must": [
                {"match": {"content": query}}
            ]
        }
    }

    # Apply folder filter if provided
    if folder_filter:
        # Normalize backslashes if user typed them
        folder_filter = folder_filter.replace("\\", "/")
        es_query["bool"]["filter"] = [
            {"wildcard": {"file_path": f"*{folder_filter}*"}}
        ]

    try:
        response = es.search(
            index=INDEX_NAME,
            query=es_query,
            size=top_k,
            _source=["file_name", "file_path", "content"]
        )
        return response['hits']['hits']
    except NotFoundError:
        print("Index not found. Please run the indexer first.")
        return []

def ask_llama(query, search_results):
    """Passes the retrieved context to Llama 3 for an answer."""
    if not search_results:
        return "No relevant documents found to answer your query."

    context = ""
    for idx, hit in enumerate(search_results, 1):
        source = hit['_source']
        context += f"\n--- Document {idx}: {source['file_name']} ---\n"
        # Truncate content to avoid exceeding context limits
        context += source['content'][:1500] + "...\n"

    template = """
    You are a helpful assistant. Answer the following question based ONLY on the provided context. 
    If the answer is not in the context, state that you do not know.

    Context:
    {context}

    Question: {question}

    Answer:
    """
    
    prompt = PromptTemplate(template=template, input_variables=["context", "question"])
    formatted_prompt = prompt.format(context=context, question=query)
    
    print("\nThinking... (Llama 3 is generating the response)\n")
    response = llm.invoke(formatted_prompt)
    return response

# ==========================================
# CLI ENTRY POINT
# ==========================================
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Vectorless File Search & RAG with Elasticsearch and Llama 3")
    parser.add_argument("--index", action="store_true", help="Crawl and index the configured parent directory")
    parser.add_argument("--query", type=str, help="The question or search query")
    parser.add_argument("--folder", type=str, help="Optional: Narrow search to a specific folder name")
    
    args = parser.parse_args()

    if args.index:
        index_files()
    
    if args.query:
        print(f"Searching for: '{args.query}'...")
        hits = search_files(args.query, args.folder)
        
        print("\n" + "="*50)
        print("SEARCH RESULTS (Ranked by BM25 Score)")
        print("="*50)
        
        if hits:
            for hit in hits:
                score = hit['_score']
                path = hit['_source']['file_path'].replace("/", "\\") # Convert back to Windows format for display
                print(f"[Score: {score:.4f}] {path}")
            
            print("\n" + "="*50)
            print("LLM SYNTHESIS (Llama 3)")
            print("="*50)
            answer = ask_llama(args.query, hits)
            print(answer)
        else:
            print("No matching files found.")