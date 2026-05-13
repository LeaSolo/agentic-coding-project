import os
import ssl
import urllib3
from dotenv import load_dotenv
from llama_index.embeddings.cohere import CohereEmbedding
from llama_index.llms.cohere import Cohere 
from llama_index.core import Settings, SimpleDirectoryReader, VectorStoreIndex
from llama_index.core.node_parser import SentenceSplitter

# תיקון SSL לנטפרי
ssl._create_default_https_context = ssl._create_unverified_context
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

load_dotenv()

# --- הגדרת המודלים של Cohere ---
# Embedding נשאר אותו דבר
Settings.embed_model = CohereEmbedding(api_key=os.getenv("COHERE_API_KEY"), model_name="embed-multilingual-v3.0")

# עדכון שם המודל לגרסה שנתמכת ב-2026: command-r-08-2024
Settings.llm = Cohere(api_key=os.getenv("COHERE_API_KEY"), model="command-r-08-2024")

# --- טעינת מסמכים ---
folders_to_load = ["./agentic", "./src/data"]
all_documents = []
for folder in folders_to_load:
    if os.path.exists(folder):
        reader = SimpleDirectoryReader(input_dir=folder, recursive=True)
        all_documents.extend(reader.load_data())

print(f"נטענו {len(all_documents)} מסמכים.")

# --- חיתוך למקטעים ---
parser = SentenceSplitter(chunk_size=512, chunk_overlap=20)
nodes = parser.get_nodes_from_documents(all_documents)
print(f"המידע חולק ל-{len(nodes)} מקטעים.")

# --- יצירת אינדקס מקומי ---
index = VectorStoreIndex(nodes)
index.storage_context.persist(persist_dir="./storage")
print("הנתונים אונדקסו ונשמרו מקומית!")

# --- שאילתה סופית ---
query_engine = index.as_query_engine()
response = query_engine.query("מה המשימות העיקריות שמופיעות בתיעוד?")

print("\n--- תשובה סופית: ---")
print(response)