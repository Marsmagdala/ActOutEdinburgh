# FreeLLM — get a free LLM API working right now

Every serious free way to call a large language model, as of **July 2026**,
plus `freellm.py` — a single zero-install script that works with all of them.

## Fastest path (about 2 minutes)

1. Go to **[console.groq.com](https://console.groq.com)** and sign in
   (Google account works, no credit card).
2. Create an API key, then in a terminal:

   ```sh
   export GROQ_API_KEY=paste-your-key-here
   python3 freellm.py "write me a two-line improv warm-up"
   ```

3. That's it. `python3 freellm.py --chat` starts a back-and-forth chat.

The script needs nothing installed beyond Python 3 (already on Macs and most
Linux; on Windows get it from python.org).

## The free options compared

| Provider | Free tier (approx.) | Best for | Get a key |
|---|---|---|---|
| **Groq** | ~1,000 requests/day, Llama 3.3 70B | Speed, easiest signup | [console.groq.com](https://console.groq.com) |
| **Google Gemini** | Flash-Lite ~1,000+ req/day, Flash ~250–1,500 req/day | Best model quality free | [aistudio.google.com](https://aistudio.google.com) |
| **Cerebras** | ~1M tokens/day | Big daily volume, fastest output | [cloud.cerebras.ai](https://cloud.cerebras.ai) |
| **OpenRouter** | ~50 req/day (1,000/day after a one-off $10 top-up), 15–20 `:free` models | Trying many models with one key | [openrouter.ai](https://openrouter.ai) |
| **NVIDIA NIM** | Free credits on signup | Open models, generous credits | [build.nvidia.com](https://build.nvidia.com) |
| **GitHub Models** | Free with any GitHub account | Already have GitHub | [github.com/settings/tokens](https://github.com/settings/tokens) (scope: `models:read`) |
| **Mistral** | Free "experiment" tier | EU-hosted models | [console.mistral.ai](https://console.mistral.ai) |
| **Ollama** (local) | Unlimited — runs on your computer | Privacy, offline, truly no account | [ollama.com](https://ollama.com) |

None of the cloud signups above require a credit card. `freellm.py`
auto-detects whichever key you set (`GROQ_API_KEY`, `GEMINI_API_KEY`,
`CEREBRAS_API_KEY`, `OPENROUTER_API_KEY`, `NVIDIA_API_KEY`, `GITHUB_TOKEN`,
`MISTRAL_API_KEY`) and just works; `--provider` forces a specific one.

## Actually *downloading* an LLM (free, runs offline)

If you want the model on your own machine rather than an API:

```sh
# install from https://ollama.com (Mac / Windows / Linux), then:
ollama pull llama3.2        # ~2 GB download, runs on a normal laptop
ollama run llama3.2         # chat in the terminal
python3 freellm.py "hello"  # the script finds local Ollama automatically
```

Bigger machines can pull bigger models (`llama3.3`, `qwen3`, `gemma3`).
Nothing leaves your computer.

## Fine print worth knowing

- **Limits move around.** Free tiers are rearranged frequently (OpenRouter's
  free-model list visibly rotates week to week). If a model 404s, run
  `python3 freellm.py --models` for the live free list, or check the
  provider's console for today's quotas.
- **Free usually means your prompts may be used for training.** Keep private
  or client data off free cloud tiers — that's largely what the paid tiers
  sell. Local Ollama has no such caveat.
- **Rate-limit errors (HTTP 429) are normal** on free tiers — wait a minute,
  or set a second provider's key and switch with `--provider`.

## Script cheat-sheet

```sh
python3 freellm.py "your question"          # one-shot
python3 freellm.py --chat                   # conversation
python3 freellm.py --list                   # providers + which keys are set
python3 freellm.py --models                 # live OpenRouter :free models
python3 freellm.py --provider gemini "hi"   # pick provider
python3 freellm.py --model llama-3.1-8b-instant "hi"   # pick model
FREELLM_BASE_URL=... FREELLM_API_KEY=... FREELLM_MODEL=...   # any OpenAI-compatible API
```

*Sources: [OpenRouter free-API comparison](https://openrouter.ai/blog/tutorials/free-llm-apis-compared/),
[free-tier round-up](https://wetheflywheel.com/en/ai-model-access/free-llm-api-tiers-2026/),
[Gemini free-tier limits](https://tokenmix.ai/blog/gemini-api-free-tier-limits),
[OpenRouter free models, Jul 2026](https://costgoat.com/pricing/openrouter-free-models).
Checked 29 July 2026 — expect drift.*
