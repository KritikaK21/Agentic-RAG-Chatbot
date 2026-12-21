import gradio as gr
import os
import uuid

# ── Globals ───────────────────────────────────────────────────────────────────
_embeddings = None
_vectorstore = None

def get_embeddings():
    global _embeddings
    if _embeddings is None:
        from langchain_huggingface import HuggingFaceEmbeddings
        _embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
    return _embeddings

# ── Agents ────────────────────────────────────────────────────────────────────

def ingestion_agent(file_path, original_name):
    from utils.file_parser import parse_file
    text = parse_file(file_path)
    return {
        "type": "DOC_INGESTED",
        "sender": "IngestionAgent",
        "receiver": "RetrievalAgent",
        "trace_id": str(uuid.uuid4()),
        "payload": {"text": text, "filename": original_name},
    }

def build_vectorstore(messages):
    from langchain_core.documents import Document
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    from langchain_chroma import Chroma

    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    all_docs = []
    for msg in messages:
        for chunk in splitter.split_text(msg["payload"]["text"]):
            all_docs.append(Document(
                page_content=chunk,
                metadata={"source": msg["payload"]["filename"]}
            ))
    return Chroma.from_documents(all_docs, embedding=get_embeddings())

def retrieval_agent(vectorstore, query, top_k=3):
    docs = vectorstore.as_retriever(search_kwargs={"k": top_k}).invoke(query)
    return {
        "type": "CONTEXT_RESPONSE",
        "sender": "RetrievalAgent",
        "receiver": "LLMResponseAgent",
        "trace_id": str(uuid.uuid4()),
        "payload": {
            "top_chunks": [d.page_content for d in docs],
            "sources": list({d.metadata.get("source", "unknown") for d in docs}),
            "query": query,
        },
    }

_llm = None

def get_llm():
    global _llm
    if _llm is None:
        from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
        name = "google/flan-t5-base"
        _llm = (AutoTokenizer.from_pretrained(name),
                AutoModelForSeq2SeqLM.from_pretrained(name))
    return _llm

def llm_response_agent(ctx_msg):
    tokenizer, model = get_llm()
    query = ctx_msg["payload"]["query"]
    context = "\n\n".join(ctx_msg["payload"]["top_chunks"])
    prompt = (f"Answer the question using only the context. "
              f"If the context does not contain the answer, reply 'unanswerable'.\n\n"
              f"Question: {query}\n\nContext:\n{context}\n\nAnswer:")

    inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=512)
    outputs = model.generate(**inputs, max_new_tokens=100)
    answer = tokenizer.decode(outputs[0], skip_special_tokens=True)

    return {
        "type": "FINAL_ANSWER",
        "sender": "LLMResponseAgent",
        "receiver": "UI",
        "trace_id": ctx_msg["trace_id"],
        "payload": {"answer": answer, "sources": ctx_msg["payload"]["sources"]},
    }

# ── Handlers ──────────────────────────────────────────────────────────────────

def process_documents(files):
    global _vectorstore
    if not files:
        return "⚠️ Please upload at least one file."
    try:
        msgs = []
        for f in files:
            path = f.name if hasattr(f, "name") else f
            msgs.append(ingestion_agent(path, os.path.basename(path)))
        _vectorstore = build_vectorstore(msgs)
        names = [os.path.basename(f.name if hasattr(f, "name") else f) for f in files]
        return "✅ Processed:\n" + "\n".join(f"• {n}" for n in names)
    except Exception as e:
        return f"❌ Error: {str(e)}"

def chat(message, history):
    global _vectorstore
    if not message or not message.strip():
        return history, ""

    if _vectorstore is None:
        return history + [{"role": "user", "content": message},
                          {"role": "assistant", "content": "⚠️ Please upload and process documents first."}], ""
    try:
        ctx = retrieval_agent(_vectorstore, message)
        ans = llm_response_agent(ctx)
        answer = ans["payload"]["answer"]
        sources = ans["payload"]["sources"]
        if sources:
            answer += f"\n\n📄 Sources: {', '.join(sources)}"
    except Exception as e:
        answer = f"❌ Error: {str(e)}"

    return history + [{"role": "user", "content": message},
                      {"role": "assistant", "content": answer}], ""

# ── UI ────────────────────────────────────────────────────────────────────────

with gr.Blocks(title="Agentic RAG Chatbot") as demo:
    gr.Markdown("""
    # 🤖 Agentic RAG Chatbot
    **Multi-format Document QA · Agent-based Architecture · MCP-style Messaging**
    Upload documents → click **Process Documents** → ask questions.
    Supports **PDF, DOCX, PPTX, CSV, TXT** — no API key required.
    """)

    with gr.Row():
        with gr.Column(scale=1):
            gr.Markdown("### 📂 Upload Documents")
            file_input = gr.File(
                file_types=[".pdf", ".docx", ".pptx", ".csv", ".txt"],
                file_count="multiple",
                label="Upload files"
            )
            process_btn = gr.Button("⚙️ Process Documents", variant="primary")
            status_box = gr.Textbox(label="Status", lines=4, interactive=False)

            gr.Markdown("""
            ---
            ### 🏗 Architecture
            ```
            User
             └─ CoordinatorAgent
                 ├─ IngestionAgent
                 ├─ RetrievalAgent
                 └─ LLMResponseAgent
            ```
            **Retrieval:** Semantic search (all-MiniLM-L6-v2)
            **Vector Store:** Chroma
            """)

        with gr.Column(scale=2):
            gr.Markdown("### 💬 Ask Questions")
            chatbot = gr.Chatbot(height=450, label="Chat")
            msg_input = gr.Textbox(
                placeholder="Ask something about your documents...",
                label="Your question",
                lines=2
            )
            with gr.Row():
                send_btn = gr.Button("Send", variant="primary")
                clear_btn = gr.Button("Clear", variant="secondary")

    process_btn.click(fn=process_documents, inputs=[file_input], outputs=[status_box])
    send_btn.click(fn=chat, inputs=[msg_input, chatbot], outputs=[chatbot, msg_input])
    msg_input.submit(fn=chat, inputs=[msg_input, chatbot], outputs=[chatbot, msg_input])
    clear_btn.click(fn=lambda: ([], ""), outputs=[chatbot, msg_input])

demo.launch()
