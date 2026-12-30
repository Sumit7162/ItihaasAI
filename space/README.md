---
title: IthaasAI
emoji: 🏛️
colorFrom: yellow
colorTo: red
sdk: gradio
sdk_version: 6.34.0
python_version: "3.12"
app_file: app.py
models:
- unsloth/Llama-3.2-3B-Instruct
short_description: Ask about Indian history, with sources
---

An Indian history chatbot: Llama 3.2 3B with a history LoRA adapter, answering from a searchable library.

Library text is from English Wikipedia, licensed [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/); it was split into passages, and each one keeps a link to its article. Built with Llama. Answers can be wrong, so check the sources.
