# d:\texinity-code-reviewr\ai-reviewer-mvp\app\vector_store\connection.py
import chromadb
from typing import List, Dict, Any
from app.ingestion.chunker import CodeChunk

# 1. Initialize a persistent ChromaDB client
client = chromadb.PersistentClient(path="./chroma_db")

# 2. Create or get a collection. This is where your vectors will be stored.
collection = client.get_or_create_collection(name="code_collection")

def add_chunks_to_db(chunks: List[CodeChunk], embeddings: List[List[float]]):
    # ChromaDB requires string IDs. We'll create them from the file path and chunk index.
    ids = [f"{chunk.file_path}_{i}" for i, chunk in enumerate(chunks)]
    
    # Store the content of the chunk itself in the documents.
    documents = []
    for chunk in chunks:
        # Start with the basic information
        # doc_parts = [
        #     f"File Path: {chunk.file_path}",
        #     f"Type: {chunk.chunk_type}",
        # ]

        # Conditionally add the parent class if it exists
        # if chunk.parent_class:
        #     doc_parts.append(f"Parent Class: {chunk.parent_class}")

        # # Conditionally add the docstring if it exists
        # if chunk.docstring:
        #     doc_parts.append(f"Docstring: {chunk.docstring}")
            
        # Add the code itself, separated by a clear marker
        # doc_pas.append(f"---\nCode:\n{chunk.code}")
        documents.append(f"---\nCode:\n{chunk.code}")
        
        
        # Join all the parts together into a single string
        # documents.append("\n".join(doc_parts))



    # Store metadata for each chunk, which is useful for filtering later.
    metadatas = [{
        "file_path": str(chunk.file_path),
        "chunk_type": str(chunk.chunk_type),
        "name": str(chunk.name),
        "start_line": str(chunk.start_line),
        "end_line": str(chunk.end_line),
        "parent_class": str(chunk.parent_class),
        "docstring": str(chunk.docstring)
    } for chunk in chunks]

    # use collection.add if you want to add to existing data, or collection.upsert to overwrite existing entries with the same IDs
    collection.upsert(
        embeddings=embeddings,
        documents=documents,
        metadatas=metadatas,
        ids=ids
    )



#       {
#     "file_path": "D:\\texinity-code-reviewr\\Tool Calling\\app.py",
#     "chunk_type": "function",
#     "name": "display_upload_section",
#     "code": "def display_upload_section():\n    \"\"\"Display document upload section\"\"\"\n    st.markdown('<div class=\"upload-section\">', unsafe_allow_html=True)\n    \n    if 'document_processed' not in st.session_state:\n        st.markdown(\"### 📄 Upload Your Document\")\n        st.markdown(\"Choose a PDF file to get started\")\n        \n        uploaded_file = st.file_uploader(\n            \"Select PDF file\",\n            type=['pdf'],\n            help=\"Upload a PDF document to ask questions about its content\",\n            label_visibility=\"collapsed\"\n        )\n        \n        if uploaded_file:\n            process_document(uploaded_file)\n    \n    else:\n        doc_info = st.session_state.qa_system.get_document_info()\n        st.markdown(f\"### ✅ Document Ready: {doc_info['filename']}\")\n        st.markdown(f\"📊 **{doc_info['pages']} pages** processed into **{doc_info['chunks']} sections**\")\n        \n        col1, col2 = st.columns([1, 1])\n        with col1:\n            if st.button(\"📄 Upload Different Document\", use_container_width=True):\n                reset_session()\n                st.rerun()\n        \n        with col2:\n            if st.button(\"🗑️ Clear Conversation\", use_container_width=True):\n                st.session_state.qa_system.clear_conversation()\n                st.session_state.messages = []\n                st.success(\"Conversation cleared!\")\n                st.rerun()\n    \n    st.markdown('</div>', unsafe_allow_html=True)",
#     "start_line": 97,
#     "end_line": 133,
#     "parent_class": null,
#     "docstring": "Display document upload section"
#   }




def get_stored_chunks(limit: int = 10):
    results = collection.get(
        limit=limit,
        include=["metadatas", "documents", "embeddings"] # Specify what data to include
    )
    return results

def query_db(query_embeddings: List[List[float]], n_results: int = 5) -> Dict[str, Any]:
    """
    Queries the ChromaDB collection for similar embeddings.
    """
    results = collection.query(
        query_embeddings=query_embeddings,
        n_results=n_results,
        include=["metadatas", "documents", "distances"]
    )
    return results