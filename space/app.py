"""IthaasAI on Hugging Face ZeroGPU: Llama 3.2 3B + history LoRA + hybrid search."""
import spaces  # must be imported before torch
import gradio as gr
import torch
import os
import time
from itertools import chain
from pathlib import Path
from threading import Thread

from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer, TextIteratorStreamer

from app.rag.agent import STYLES, decide
from app.rag.encoders import cpu_count
from app.rag.pipeline import build_messages, rag_pipeline
from app.rag.sections import SENTENCE_END, Repeats, plan, section_message, section_passages, start

BASE = "unsloth/Llama-3.2-3B-Instruct"
ADAPTER = "adapter" if Path("adapter").is_dir() else "Sumit67/llama-indian-history-v4"
MAX_QUESTION_CHARS = 1000
MAX_HISTORY = 6  # messages the model sees
MAX_PROMPT_TOKENS = 4096

tokenizer = AutoTokenizer.from_pretrained(BASE)
model = AutoModelForCausalLM.from_pretrained(BASE, dtype=torch.bfloat16)
# Load and merge on the CPU: ZeroGPU has no real GPU until a question arrives.
model = PeftModel.from_pretrained(model, ADAPTER, torch_device="cpu").merge_and_unload().eval().to("cuda")


print(f"CPUs: {cpu_count()} usable, {os.cpu_count()} on the machine", flush=True)
rag_pipeline.retrieve("Who was Ashoka?")  # load the search models now, not on the first question


def gpu_seconds(messages, turns=(), headings=(), max_new_tokens=700):
    """GPU time to reserve. Visitors with less than this left today are refused, so keep it low."""
    return 24 if turns else 14


@spaces.GPU(duration=gpu_seconds)
def generate(messages, turns=(), headings=(), max_new_tokens=700):
    """Yield the answer so far as it is written. With `turns`, writes one headed part per turn."""
    messages, done, repeats = list(messages), "", Repeats()
    for n in range(max(1, len(turns))):
        if turns:
            messages.append(turns[n])
        inputs = tokenizer.apply_chat_template(
            messages, add_generation_prompt=True, return_tensors="pt", return_dict=True
        ).to("cuda")
        streamer = TextIteratorStreamer(tokenizer, skip_prompt=True, skip_special_tokens=True)
        Thread(target=model.generate, kwargs=dict(
            **inputs, streamer=streamer, max_new_tokens=max_new_tokens, do_sample=True, temperature=0.2, top_p=0.9,
            repetition_penalty=1.05, pad_token_id=tokenizer.eos_token_id,
        )).start()
        text = ""
        if not turns:
            for piece in streamer:
                text += piece
                yield text
            return
        # Parts: show whole sentences, and leave out those an earlier part already said.
        kept, waiting = "", ""
        heading = f"{chr(10) * 2 if done else ''}## {headings[n]}{chr(10) * 2}"
        for piece in chain(streamer, [None]):
            waiting += piece or ""
            text += piece or ""
            sentences = SENTENCE_END.split(waiting)
            ready, waiting = (sentences, "") if piece is None else (sentences[:-1], sentences[-1])
            fresh = [s.strip() for s in ready if s.strip() and not repeats.seen(s)]
            if fresh:
                kept = f"{kept} {' '.join(fresh)}".strip()
                yield done + heading + kept
        if kept:
            done += heading + kept
        repeats.add(kept)
        messages.append({"role": "assistant", "content": text.strip()})


def clean_history(history):
    """Keep only recent user/assistant text, whatever the caller sends."""
    out = []
    for m in (history or [])[-20:]:
        content = m.get("content") if isinstance(m, dict) else None
        if isinstance(content, list):
            content = "".join(p.get("text", "") for p in content if isinstance(p, dict))
        if isinstance(content, str) and content.strip() and m.get("role") in ("user", "assistant"):
            out.append({"role": m["role"], "content": content.split("\n\n**Sources**")[0][:3000]})
    return out


def cite(chunks):
    """One source per article, best first."""
    best = {}
    for c in chunks:
        best.setdefault(c["title"], {"source": c["title"], "section": c["section"], "url": c["url"],
                                     "relevance_score": round(c["score"], 3)})
    return list(best.values())


def ask(message: str, history: list) -> dict:
    """Answer one message. Streams {"answer", "sources", "kind"}; used by the website.

    kind: "chat" for small talk, "history" for an answer from the library, "general" for one without a source.
    """
    message = (message or "").strip()[:MAX_QUESTION_CHARS]
    if not message:
        raise gr.Error("Please type a question.")
    history = clean_history(history)
    decision = decide(message, history)
    if decision.reply:
        yield {"answer": decision.reply, "sources": [], "kind": "chat"}
        return
    question = decision.question
    if question != message:  # about an earlier question: go back to that point in the chat
        history = history[:max(n for n, m in enumerate(history) if m["content"] == question)]
    history = history[-MAX_HISTORY:]

    began = time.time()
    parts = [] if decision.style in STYLES else plan(question, detailed=decision.style == "detail")
    if parts:
        found = section_passages(rag_pipeline, question, parts, history)
        chunks = [c for group in found for c in group]
        if found[0]:
            # A part without passages would be written from memory, so leave it out.
            parts, found = zip(*[(p, f) for p, f in zip(parts, found) if f])
            short = [{**m, "content": m["content"][:800]} for m in history[-2:]]
            turns = [section_message(p, question, f, n == 0) for n, (p, f) in enumerate(zip(parts, found))]
            answer = generate(start(short), turns, [p.heading for p in parts], 350)
        else:
            parts = []
    if not parts:
        chunks = rag_pipeline.retrieve(question, history)
        messages = build_messages(question, chunks, history, STYLES.get(decision.style, ""))
        while len(messages) > 2 and len(tokenizer.apply_chat_template(messages, tokenize=False)) > MAX_PROMPT_TOKENS * 4:
            del messages[1]  # oldest turn
        answer = generate(messages)
    print(f"search {time.time() - began:.1f}s, {len(chunks)} passages, {len(parts)} parts", flush=True)
    sources, kind = cite(chunks), "history" if chunks else "general"
    for text in answer:
        yield {"answer": text, "sources": sources, "kind": kind}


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
