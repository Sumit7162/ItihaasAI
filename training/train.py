"""Fine-tune Llama 3.2 3B on Indian history (QLoRA, one Kaggle T4). No tokens needed."""
import json, os, random, re

SMOKE = False  # True: 5-step test run. False: full training.

BASE = "unsloth/Llama-3.2-3B-Instruct"
DATASET = "wizardoftrap/indianHistoryEnhanced"
OUT = "/kaggle/working"
# Keep identical to the system prompt the backend uses.
SYSTEM = (
    "You are an Indian History Assistant, a knowledgeable AI specialized in Indian history. "
    "You provide accurate, detailed, and educational answers about Indian history topics. "
    "Use the provided context to inform your answers when available. "
    "Answer in a clear, engaging, and informative manner suitable for students and history enthusiasts."
)

# Rows that point at a passage the reader never sees.
SOURCE_REF = re.compile(
    r"\b(the|this|given|provided) (source|passage|text|excerpt|chapter|document)s?\b|\b(figure|fig\.) \d", re.I)
NON_INDIA = re.compile(
    r"\b(europe\w*|france|french|germany|german|nazi\w*|africa\w*|america\w*|vietnam\w*|china|chinese|japan\w*)\b", re.I)


def keep(row):
    both = row["input"] + " " + row["output"]
    if SOURCE_REF.search(both):
        return False
    return not (NON_INDIA.search(both) and not re.search(r"\bindia", both, re.I))


def to_chat(row):
    return {
        "prompt": [{"role": "system", "content": SYSTEM},
                   {"role": "user", "content": row["input"].strip()}],
        "completion": [{"role": "assistant", "content": row["output"].strip()}],
    }


def main():
    import subprocess, sys
    os.environ["CUDA_VISIBLE_DEVICES"] = "0"  # one GPU: avoids DataParallel with 4-bit
    os.environ["HF_HOME"] = "/kaggle/temp/hf"  # keep the base model out of the output
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "-U", "trl", "peft", "bitsandbytes"])

    import torch
    from datasets import load_dataset
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, set_seed
    from trl import SFTConfig, SFTTrainer

    set_seed(42)
    print("GPU:", torch.cuda.get_device_name(0), flush=True)

    raw = load_dataset(DATASET, split="train")
    data = raw.filter(keep)
    print(f"rows: {len(raw)} -> {len(data)}")
    data = data.map(to_chat, remove_columns=data.column_names)
    split = data.train_test_split(test_size=0.05, seed=42)
    train, test = split["train"], split["test"]
    if SMOKE:
        train, test = train.select(range(80)), test.select(range(16))
    print(f"train {len(train)}, held out {len(test)}")

    tok = AutoTokenizer.from_pretrained(BASE)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(
        BASE, device_map={"": 0}, dtype=torch.float16,
        quantization_config=BitsAndBytesConfig(
            load_in_4bit=True, bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.float16, bnb_4bit_use_double_quant=True))

    # Order matters: prepare first, then add a NEW LoRA. The reverse freezes the LoRA.
    model = prepare_model_for_kbit_training(model)
    model = get_peft_model(model, LoraConfig(
        r=16, lora_alpha=32, lora_dropout=0.05, task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]))

    trainer = SFTTrainer(
        model=model, processing_class=tok, train_dataset=train, eval_dataset=test,
        args=SFTConfig(
            output_dir="/kaggle/temp/checkpoints",
            num_train_epochs=2, max_steps=5 if SMOKE else -1,
            per_device_train_batch_size=2, per_device_eval_batch_size=2,
            gradient_accumulation_steps=8, gradient_checkpointing=True,
            learning_rate=1e-4, warmup_steps=1 if SMOKE else 20, lr_scheduler_type="cosine",
            max_length=768, fp16=True, bf16=False, logging_steps=1 if SMOKE else 10,
            save_strategy="no", report_to="none", seed=42))
    for p in trainer.model.parameters():  # fp16 loss scaling needs float32 LoRA weights
        if p.requires_grad:
            p.data = p.data.float()

    trainable = sum(p.numel() for p in trainer.model.parameters() if p.requires_grad)
    print(f"trainable params: {trainable:,}")
    assert trainable > 0, "LoRA is frozen: nothing would train"
    probe = next(p for n, p in trainer.model.named_parameters() if "lora_B" in n)

    # A new LoRA starts as a no-op, so this first score is the base model's.
    base_loss = trainer.evaluate()["eval_loss"]
    trainer.train()
    tuned_loss = trainer.evaluate()["eval_loss"]
    assert probe.abs().sum().item() > 0, "LoRA weights did not change"
    print(f"held-out loss: base {base_loss:.4f} -> tuned {tuned_loss:.4f}")

    trainer.model.save_pretrained(f"{OUT}/adapter")
    tok.save_pretrained(f"{OUT}/adapter")

    # Same questions, base vs tuned, for a person to read.
    questions = [
        "Who was Chandragupta Maurya and why is he important?",
        "Why did Ashoka change after the Kalinga War?",
        "When was the First Battle of Panipat and who fought in it?",
        "What caused the Revolt of 1857?",
        "What was the Quit India Movement?",
        "Who founded the Vijayanagara Empire?",
        "What were Shivaji's main administrative reforms?",
        "Why did Gandhi call off the Non-Cooperation Movement?",
    ]
    random.seed(1)
    questions += [r["prompt"][1]["content"] for r in random.sample(list(test), 8)]
    if SMOKE:
        questions = questions[:2]
    m = trainer.model.eval()
    m.config.use_cache = True

    def ask(q):
        enc = tok.apply_chat_template(
            [{"role": "system", "content": SYSTEM}, {"role": "user", "content": q}],
            add_generation_prompt=True, return_tensors="pt", return_dict=True).to("cuda")
        with torch.no_grad(), torch.autocast("cuda", dtype=torch.float16):
            out = m.generate(**enc, max_new_tokens=300, do_sample=False, pad_token_id=tok.pad_token_id)
        return tok.decode(out[0][enc["input_ids"].shape[1]:], skip_special_tokens=True).strip()

    answers = []
    for q in questions:
        tuned = ask(q)
        with m.disable_adapter():
            base = ask(q)
        answers.append({"question": q, "base": base, "tuned": tuned})
    with open(f"{OUT}/results.json", "w", encoding="utf-8") as f:
        json.dump({"smoke": SMOKE, "train_rows": len(train), "base_loss": base_loss,
                   "tuned_loss": tuned_loss, "answers": answers}, f, ensure_ascii=False, indent=2)
    print("DONE")


if __name__ == "__main__":
    main()
