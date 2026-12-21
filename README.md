# 🤖 Agentic RAG Chatbot — Multi-Format Document Q&A

A Retrieval-Augmented Generation (RAG) chatbot that answers natural-language questions from documents across multiple formats — PDF, DOCX, PPTX, CSV, and TXT.

The pipeline is split into separate stages — ingestion, retrieval, and response generation — that pass structured, typed messages between each other rather than running as one monolithic function. This keeps each stage easy to test and swap out independently.

---

## 🚀 Live Demo

**Deployed on Hugging Face Spaces:**
👉 [https://huggingface.co/spaces/kritikaaggarwal22/agentic-rag-chatbot](https://huggingface.co/spaces/kritikaaggarwal22/agentic-rag-chatbot)

---

## 🚩 What This Solves

- Upload one or more PDF, DOCX, PPTX, CSV, or TXT files
- The app parses, chunks, embeds, and indexes them into a vector store
- Ask questions in natural language
- Answers are grounded in the retrieved chunks, with sources cited — and the model is told to say "unanswerable" rather than guess when the context doesn't contain the answer

---

## ⚡ Key Features

- **Multi-format ingestion** — PDF, DOCX, PPTX, CSV, TXT parsed into a unified pipeline
- **Structured message-passing** — ingestion, retrieval, and response stages exchange typed dict messages (`DOC_INGESTED`, `CONTEXT_RESPONSE`, `FINAL_ANSWER`), so each step is traceable
- **Semantic search** — `all-MiniLM-L6-v2` sentence-transformer embeddings + ChromaDB
- **Local LLM, no API key** — answers generated with `google/flan-t5-base`, run locally via Hugging Face `transformers`
- **Grounded, source-cited answers** — the model is prompted to reply "unanswerable" when the uploaded documents don't contain the answer
- **Gradio UI** — upload documents, process them, and ask questions interactively

---

## 🏗 Architecture

```
User → Gradio UI
         ├── process_documents() → ingestion_agent (parse file) → build_vectorstore (chunk + embed + store in Chroma)
         └── chat() → retrieval_agent (embed query, top-k search) → llm_response_agent (FLAN-T5 generates grounded answer)
```

### Example message (internal)
```json
{
  "type": "CONTEXT_RESPONSE",
  "sender": "RetrievalAgent",
  "receiver": "LLMResponseAgent",
  "trace_id": "abc-123",
  "payload": {
    "top_chunks": ["..."],
    "sources": ["report.pdf"],
    "query": "What are the KPIs?"
  }
}
```

---

## 🧰 Tech Stack

| Component | Tool |
|-----------|------|
| UI | Gradio |
| LLM | `google/flan-t5-base` (local, via Hugging Face `transformers`) |
| Embeddings | Sentence Transformers (`all-MiniLM-L6-v2`) |
| Vector Store | ChromaDB |
| File Parsing | PyMuPDF, python-docx, pandas, python-pptx |

---

## ⚙️ Configuration

| Parameter | Value |
|-----------|-------|
| Chunk size | 500 characters |
| Chunk overlap | 50 characters |
| Top-k retrieval | 3 chunks |
| Supported formats | PDF, DOCX, PPTX, CSV, TXT |

---

## 📸 Screenshots

### Initial state
![Initial state](screenshots/initial_state.png)

### After processing a document
![Document processed](screenshots/document_processed.png)

### Grounded Q&A — including a correct "unanswerable"
![Q&A example](screenshots/qa_example.png)

---

## 🚀 Getting Started

### 1. Clone the repository
```bash
git clone https://github.com/KritikaK21/agentic-rag-chatbot.git
cd agentic-rag-chatbot
```

### 2. Create a virtual environment
```bash
python -m venv venv
source venv/bin/activate      # Mac/Linux
venv\Scripts\activate         # Windows
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the app
```bash
python app.py
```
No API key or `.env` file needed — the LLM runs locally. The first query will be slower while the model downloads.

---

## 💡 Why Split Into Stages Instead of One Script?

| | Monolithic script | This project |
|---|---|---|
| Debugging | One big pipeline | Isolate ingestion, retrieval, or generation separately |
| Extensibility | Risky changes | Swap the embedding model, LLM, or vector store independently |
| Traceability | Limited | Each stage passes a typed message you can log |

---

## 🧪 Example Queries to Try

After uploading a document:
- *"Summarise the key findings in this document"*
- *"What does the document say about [topic]?"*
- *"Is [claim] mentioned anywhere in the uploaded files?"*

---

## 🔮 Roadmap

- [ ] Replace screenshots with the current Gradio UI
- [ ] Add a repeatable evaluation set (20–30 Q&A pairs with expected answers)
- [ ] LangGraph integration for agentic tool-calling (retry, rewritten queries, refusal logic)
- [ ] Persistent chat history
- [ ] Authentication and multi-user support

---

## 🙋 About

Built by **Kritika Aggarwal**
- 🐙 GitHub: [KritikaK21](https://github.com/KritikaK21)
- 💼 LinkedIn: [kritika-aggarwal-734997249](https://linkedin.com/in/kritika-aggarwal-734997249/)

---

## 📄 License

MIT License — feel free to use, modify and build on this.
