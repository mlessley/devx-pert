import os
import statistics
from pathlib import Path
from typing import List
from dotenv import load_dotenv

# load_dotenv() reads the .env file and makes variables available in os.environ.
load_dotenv()

from langchain_community.document_loaders.parsers import LanguageParser
from langchain_text_splitters import Language, RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_community.document_loaders.blob_loaders import Blob
import chromadb

# Configuration
CHROMA_HOST = os.getenv("CHROMA_HOST", "chroma")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", 8000))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

def get_repo_files(root_path: str) -> List[Path]:
    """
    Manual Pre-Filtering because GenericLoader.from_filesystem is broken (does not support recursive excludes).
    Crawl the filesystem using pathlib for full control.
    """
    root = Path(root_path)
    all_files = []
    
    # Define folders we want to skip entirely
    exclude_dirs = {".venv", "venv", "site-packages", ".git", "__pycache__", "node_modules"}
    
    print(f"[*] Crawling {root_path} for Python files...")
    
    for path in root.rglob("*.py"):
        # Use path.parts to check every directory in the file's path.
        # If any part of the path is in our exclude list, we skip it.
        if not any(exclude in path.parts for exclude in exclude_dirs):
            all_files.append(path)
            
    return all_files

def print_chunk_stats(chunks: List[Document], max_size: int):
    """
    Analyzing chunk distribution is critical for RAG performance.
    Too many max-sized chunks might mean we're cutting off context mid-thought.
    """
    if not chunks:
        print("[!] No chunks to analyze.")
        return

    sizes = [len(c.page_content) for c in chunks]
    total_chunks = len(sizes)
    avg_size = statistics.mean(sizes)
    std_dev = statistics.stdev(sizes) if total_chunks > 1 else 0
    max_hit_count = sum(1 for s in sizes if s >= max_size)

    print("\n" + "="*50)
    print(f"{'RAG Indexing Statistics':^50}")
    print("="*50)
    print(f"{'Metric':<30} | {'Value':<15}")
    print("-" * 50)
    print(f"{'Total Chunks':<30} | {total_chunks:<15}")
    print(f"{'Average Chunk Size (char)':<30} | {avg_size:<15.2f}")
    print(f"{'Standard Deviation':<30} | {std_dev:<15.2f}")
    print(f"{'Chunks at Max Limit (' + str(max_size) + ')':<30} | {max_hit_count:<15}")
    print("="*50 + "\n")

def index_repositories(base_path: str, collection_name: str = "repo_intel"):
    """
    Indexes all repositories under a base path into ChromaDB.
    """
    files = get_repo_files(base_path)
    print(f"[*] Found {len(files)} valid Python files across all repos.")

    # Use the LanguageParser to get structural chunks
    parser = LanguageParser(language=Language.PYTHON, parser_threshold=500)
    
    documents = []
    for file_path in files:
        try:
            # LanguageParser expects a 'Blob' object.
            # We ensure the path is absolute for consistent metadata.
            abs_path = str(file_path.absolute())
            blob = Blob.from_path(abs_path)
            
            # lazy_parse on a Blob with LanguageParser automatically 
            # extracts metadata like 'language', 'content_type', and 'start_line'.
            file_docs = list(parser.lazy_parse(blob))
            
            # Ensure each document has the absolute source path in its metadata
            for doc in file_docs:
                doc.metadata["source"] = abs_path
                
            documents.extend(file_docs)
        except Exception as e:
            print(f"[!] Error parsing {file_path}: {e}")

    print(f"[*] Loaded {len(documents)} structural documents.")

    # 2. Split
    chunk_size = 2000
    chunk_overlap = 200
    python_splitter = RecursiveCharacterTextSplitter.from_language(
        language=Language.PYTHON, chunk_size=chunk_size, chunk_overlap=chunk_overlap
    )
    
    # split_documents is designed to preserve metadata from the parent Document.
    # This means 'source', 'start_line', and 'content_type' will flow into the chunks.
    texts = python_splitter.split_documents(documents)
    
    # Verification of metadata preservation
    if texts:
        sample = texts[0].metadata
        required_keys = {"source", "content_type", "start_line"}
        if all(key in sample for key in required_keys):
            print(f"[*] Metadata verification passed: {required_keys} are present.")
        else:
            missing = required_keys - sample.keys()
            print(f"[!] Metadata verification failed! Missing: {missing}")
    
    # Analyze chunks before upload
    print_chunk_stats(texts, chunk_size)

    # 3. Embed and Store
    client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
    embeddings = OpenAIEmbeddings(openai_api_key=OPENAI_API_KEY)
    
    vectorstore = Chroma(
        client=client,
        collection_name=collection_name,
        embedding_function=embeddings,
    )

    # Batch upload
    batch_size = 500
    total_chunks = len(texts)
    print(f"[*] Beginning batch upload of {total_chunks} chunks to Chroma...")
    
    for i in range(0, total_chunks, batch_size):
        batch = texts[i : i + batch_size]
        vectorstore.add_documents(documents=batch)
        print(f"  [>] Indexed {min(i + batch_size, total_chunks)}/{total_chunks}...")

    print(f"[+] Successfully indexed all repositories at {base_path}")
    return vectorstore

if __name__ == "__main__":
    import sys
    # Default to indexing the entire /devx/repos volume if no path provided
    path_to_index = sys.argv[1] if len(sys.argv) > 1 else "/devx/repos"
    
    if not OPENAI_API_KEY:
        print("[!] Error: OPENAI_API_KEY environment variable not set.")
        sys.exit(1)
        
    index_repositories(path_to_index)
