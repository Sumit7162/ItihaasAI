"""
Model Manager Module
Handles loading and inference of the Hugging Face LLM model
Auto-detects GPU (CUDA) and uses it when available for faster inference
"""
import os
import json
import gc
import torch
import requests
import logging
from typing import Dict, Generator, List, Optional
from transformers import (
    AutoTokenizer,
    AutoModelForCausalLM,
    TextIteratorStreamer,
    GenerationConfig,
)
from huggingface_hub import model_info
from threading import Thread
from app.config import (
    HF_MODEL_NAME,
    HF_TOKEN,
    HF_CACHE_DIR,
    MAX_NEW_TOKENS,
    TEMPERATURE,
    TOP_P,
    REPETITION_PENALTY,
)

logger = logging.getLogger(__name__)

# Longest prompt sent to the model, in tokens
MAX_PROMPT_TOKENS = 4096

# Auto-detect device
def get_device() -> str:
    """Detect best available device: cuda, mps, or cpu"""
    if torch.cuda.is_available():
        return "cuda"
    if hasattr(torch.backends, 'mps') and torch.backends.mps.is_available():
        return "mps"
    return "cpu"

def get_torch_dtype(device: str):
    """Get optimal torch dtype for the device"""
    if device == "cuda":
        return torch.float16  # Half precision on GPU for speed & memory
    return torch.float32  # Full precision on CPU


class ModelManager:
    """
    Manages LLM model loading, caching, and inference
    Auto-detects GPU (CUDA) and uses it when available
    """

    def __init__(self):
        self.model_name = HF_MODEL_NAME
        self.model: Optional[AutoModelForCausalLM] = None
        self.tokenizer: Optional[AutoTokenizer] = None
        self._loaded = False
        self.device = get_device()
        self.torch_dtype = get_torch_dtype(self.device)

    @property
    def is_loaded(self) -> bool:
        """Check if model is loaded"""
        return self._loaded and self.model is not None

    def load_model(self) -> None:
        """
        Load model and tokenizer from Hugging Face Hub
        Auto-selects device (GPU/CPU) based on availability
        """
        if self._loaded:
            return

        logger.info(f"Loading model: {self.model_name}")
        print(f"Loading model {self.model_name} on {self.device.upper()}...")
        if self.device == "cuda":
            print(f"GPU: {torch.cuda.get_device_name(0)}")
            print(f"Memory: {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB")

        try:
            from peft import PeftModel

            # Detect if this is a PEFT/LoRA model (has adapter_config.json but no config.json)
            is_peft = False
            base_model = None
            try:
                info = model_info(self.model_name, token=HF_TOKEN if HF_TOKEN else None)
                siblings = [s.rfilename for s in info.siblings]
                has_adapter_config = "adapter_config.json" in siblings
                has_config = "config.json" in siblings
                is_peft = has_adapter_config and not has_config
                if is_peft:
                    # Fetch adapter_config.json to get the base model name
                    adapter_url = f"https://huggingface.co/{self.model_name}/raw/main/adapter_config.json"
                    resp = requests.get(
                        adapter_url,
                        headers={"Authorization": f"Bearer {HF_TOKEN}"} if HF_TOKEN else {},
                        timeout=10,
                    )
                    if resp.status_code == 200:
                        adapter_config = resp.json()
                        base_model = adapter_config.get("base_model_name_or_path")
            except Exception:
                pass

            # Load tokenizer (use base model for tokenizer if PEFT to avoid Unsloth TokenizersBackend bug)
            tokenizer_source = base_model if (is_peft and base_model) else self.model_name
            print(f"Loading tokenizer from {tokenizer_source}...")
            self.tokenizer = AutoTokenizer.from_pretrained(
                tokenizer_source,
                token=HF_TOKEN if HF_TOKEN else None,
                cache_dir=HF_CACHE_DIR,
                trust_remote_code=True,
            )

            # Set padding token if not set
            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token

            if is_peft and base_model:
                # Load the BASE model first, then apply the LoRA adapter
                print(f"Detected LoRA adapter! Base model: {base_model}")
                print(f"Loading base model {base_model}...")
                self.model = AutoModelForCausalLM.from_pretrained(
                    base_model,
                    token=HF_TOKEN if HF_TOKEN else None,
                    cache_dir=HF_CACHE_DIR,
                    torch_dtype=self.torch_dtype,
                    device_map="auto" if self.device == "cuda" else None,
                    trust_remote_code=True,
                    low_cpu_mem_usage=True,
                )
                # Move to device if not using device_map
                if self.device != "cuda":
                    self.model = self.model.to(self.device)
                # Load LoRA adapter on top of base model
                print(f"Loading LoRA adapter from {self.model_name}...")
                self.model = PeftModel.from_pretrained(
                    self.model,
                    self.model_name,
                    token=HF_TOKEN if HF_TOKEN else None,
                    cache_dir=HF_CACHE_DIR,
                )
            else:
                # Load as a regular full model
                self.model = AutoModelForCausalLM.from_pretrained(
                    self.model_name,
                    token=HF_TOKEN if HF_TOKEN else None,
                    cache_dir=HF_CACHE_DIR,
                    torch_dtype=self.torch_dtype,
                    device_map="auto" if self.device == "cuda" else None,
                    trust_remote_code=True,
                    low_cpu_mem_usage=True,
                )
                if self.device != "cuda":
                    self.model = self.model.to(self.device)

            self.model.eval()  # Set to evaluation mode
            self._loaded = True
            model_type = "LoRA adapter" if is_peft else "full model"
            print(f"Model loaded successfully on {self.device.upper()} ({model_type}): {self.model_name}")

        except Exception as e:
            logger.error(f"Failed to load model: {str(e)}")
            print(f"Error loading model: {str(e)}")
            raise

    def _encode(self, messages: List[Dict[str, str]]):
        """Tokenize messages with the chat template, dropping the oldest turns if too long"""
        messages = list(messages)
        while True:
            inputs = self.tokenizer.apply_chat_template(
                messages, add_generation_prompt=True, return_tensors="pt", return_dict=True
            )
            if inputs["input_ids"].shape[1] <= MAX_PROMPT_TOKENS or len(messages) <= 2:
                return inputs.to(self.device)
            del messages[1]  # oldest turn after the system prompt; the question is last

    def generate(
        self,
        messages: List[Dict[str, str]],
        max_new_tokens: int = MAX_NEW_TOKENS,
        temperature: float = TEMPERATURE,
        top_p: float = TOP_P,
        repetition_penalty: float = REPETITION_PENALTY,
    ) -> str:
        """
        Generate a response from the model

        Args:
            messages: Chat messages (system, earlier turns, user question)
            max_new_tokens: Maximum tokens to generate
            temperature: Sampling temperature (higher = more creative)
            top_p: Nucleus sampling parameter
            repetition_penalty: Penalty for repeated tokens

        Returns:
            Generated text response
        """
        if not self.is_loaded:
            self.load_model()

        # Apply the chat template, tokenize and move to device
        inputs = self._encode(messages)

        # Create generation config
        generation_config = GenerationConfig(
            max_new_tokens=max_new_tokens,
            temperature=temperature,
            top_p=top_p,
            repetition_penalty=repetition_penalty,
            do_sample=temperature > 0,
            pad_token_id=self.tokenizer.pad_token_id,
            eos_token_id=self.tokenizer.eos_token_id,
        )

        # Generate
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                generation_config=generation_config,
            )

        # Decode only the newly generated tokens
        new_tokens = outputs[0][inputs["input_ids"].shape[1]:]
        return self.tokenizer.decode(new_tokens, skip_special_tokens=True).strip()

    def generate_stream(
        self,
        messages: List[Dict[str, str]],
        max_new_tokens: int = MAX_NEW_TOKENS,
        temperature: float = TEMPERATURE,
        top_p: float = TOP_P,
        repetition_penalty: float = REPETITION_PENALTY,
    ) -> Generator[str, None, None]:
        """
        Stream generated tokens one by one using TextIteratorStreamer

        Args:
            messages: Chat messages (system, earlier turns, user question)
            max_new_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            top_p: Nucleus sampling parameter
            repetition_penalty: Penalty for repeated tokens

        Yields:
            Generated tokens as strings
        """
        if not self.is_loaded:
            self.load_model()

        # Apply the chat template, tokenize and move to device
        inputs = self._encode(messages)

        # Create streamer for true token-by-token streaming
        streamer = TextIteratorStreamer(
            self.tokenizer,
            skip_prompt=True,
            skip_special_tokens=True,
        )

        # Create generation config
        generation_config = GenerationConfig(
            max_new_tokens=max_new_tokens,
            temperature=temperature,
            top_p=top_p,
            repetition_penalty=repetition_penalty,
            do_sample=temperature > 0,
            pad_token_id=self.tokenizer.pad_token_id,
            eos_token_id=self.tokenizer.eos_token_id,
        )

        # Run generation in a separate thread with the streamer
        generation_kwargs = dict(
            **inputs,
            generation_config=generation_config,
            streamer=streamer,
        )

        thread = Thread(target=self.model.generate, kwargs=generation_kwargs)
        thread.start()

        # Yield tokens as they arrive from the streamer
        for token_text in streamer:
            if token_text:
                yield token_text

    def unload_model(self) -> None:
        """Unload model to free memory"""
        if self.model:
            del self.model
            self.model = None
        if self.tokenizer:
            del self.tokenizer
            self.tokenizer = None
        self._loaded = False
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        print("Model unloaded from memory")
