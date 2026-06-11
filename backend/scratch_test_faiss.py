import os
import sys
import django

# Setup django
sys.path.append(r"c:\Users\Vasundara V\OneDrive\Desktop\claude code\backend")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from services.ai.vector_store import search_faiss_index
import faiss

# The document ID from the URL in the screenshot
doc_id = "2ea58392-ca34-44ff-80db-51673c9de37f"
query = "What is the main problem this synopsis is trying to solve?"

# We will temporarily mock the threshold to 0.0 to see what the scores are
from django.conf import settings
settings.DOCUCHAT['RELEVANCE_THRESHOLD'] = -1.0

results = search_faiss_index(doc_id, query, top_k=5)
print("Top 5 results for query:", query)
for res in results:
    print(f"Vector ID: {res['faiss_vector_id']}, Score: {res['score']}")
