"""IthaasAI on Hugging Face ZeroGPU: Llama 3.2 3B + history LoRA + hybrid search."""
import spaces  # must be imported before torch
import gradio as gr
import torch
from pathlib import Path
from threading import Thread

from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer, TextIteratorStreamer

from app.rag.pipeline import build_messages, rag_pipeline

BASE = "unsloth/Llama-3.2-3B-Instruct"
ADAPTER = "adapter" if Path("adapter").is_dir() else "Sumit67/llama-indian-history-v4"
MAX_QUESTION_CHARS = 1000
MAX_HISTORY = 6  # messages
MAX_PROMPT_TOKENS = 4096

tokenizer = AutoTokenizer.from_pretrained(BASE)
model = AutoModelForCausalLM.from_pretrained(BASE, dtype=torch.bfloat16)
# Load and merge on the CPU: ZeroGPU has no real GPU until a question arrives.
model = PeftModel.from_pretrained(model, ADAPTER, torch_device="cpu").merge_and_unload().eval().to("cuda")


rag_pipeline.retrieve("Who was Ashoka?")  # load the search models now, not on the first question


@spaces.GPU(duration=20)  # answers take a few seconds; shorter requests queue faster
def generate(messages):
    """Yield the answer as it is written."""
    inputs = tokenizer.apply_chat_template(
        messages, add_generation_prompt=True, return_tensors="pt", return_dict=True
    ).to("cuda")
    streamer = TextIteratorStreamer(tokenizer, skip_prompt=True, skip_special_tokens=True)
    Thread(target=model.generate, kwargs=dict(
        **inputs, streamer=streamer, max_new_tokens=512, do_sample=True, temperature=0.2, top_p=0.9,
        repetition_penalty=1.05, pad_token_id=tokenizer.eos_token_id,
    )).start()
    text = ""
    for piece in streamer:
        text += piece
        yield text


def clean_history(history):
    """Keep only recent user/assistant text, whatever the caller sends."""
    out = []
    for m in (history or [])[-MAX_HISTORY:]:
        content = m.get("content") if isinstance(m, dict) else None
        if isinstance(content, list):
            content = "".join(p.get("text", "") for p in content if isinstance(p, dict))
        if isinstance(content, str) and content.strip() and m.get("role") in ("user", "assistant"):
            out.append({"role": m["role"], "content": content.split("\n\n**Sources**")[0][:3000]})
    return out


def ask(message: str, history: list) -> dict:
    """Answer one question. Streams {"answer", "sources"}; used by the website."""
    message = (message or "").strip()[:MAX_QUESTION_CHARS]
    if not message:
        raise gr.Error("Please type a question.")
    history = clean_history(history)
    chunks = rag_pipeline.retrieve(message, history)
    messages = build_messages(message, chunks, history)
    while len(messages) > 2 and len(tokenizer.apply_chat_template(messages, tokenize=False)) > MAX_PROMPT_TOKENS * 4:
        del messages[1]  # oldest turn
    sources = list({c["title"]: {"source": c["title"], "section": c["section"], "url": c["url"],
                                 "relevance_score": round(c["score"], 3)} for c in reversed(chunks)}.values())[::-1]
    for text in generate(messages):
        yield {"answer": text, "sources": sources}


def chat(message, history):
    result = {"answer": "", "sources": []}
    for result in ask(message, history):
        yield result["answer"]
    links = [f"- [{s['source']}]({s['url']})" if s["url"] else f"- {s['source']}" for s in result["sources"]]
    if links:
        yield result["answer"] + "\n\n**Sources**\n" + "\n".join(links)


with gr.Blocks(title="IthaasAI") as demo:
    gr.ChatInterface(
        chat,
        title="IthaasAI",
        description="Ask about Indian history. Answers can contain mistakes, so check the sources.",
        examples=["Who was Chandragupta Maurya?", "What caused the Revolt of 1857?", "Why did the Mughal Empire decline?"],
        cache_examples=False,
        api_name=False,
    )
    gr.api(ask, api_name="ask")

if __name__ == "__main__":
    demo.launch()
