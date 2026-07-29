#!/usr/bin/env python3
"""freellm — one tiny client for the big free LLM APIs.

No dependencies (Python 3.8+ stdlib only). It finds whichever free API key
you have in your environment and talks to that provider's OpenAI-compatible
endpoint. Get any ONE of these keys (all free, no card) and you're running:

  GROQ_API_KEY        console.groq.com          (fastest to set up)
  GEMINI_API_KEY      aistudio.google.com       (Google, generous daily quota)
  CEREBRAS_API_KEY    cloud.cerebras.ai         (~1M tokens/day)
  OPENROUTER_API_KEY  openrouter.ai             (many models, ':free' IDs)
  NVIDIA_API_KEY      build.nvidia.com
  GITHUB_TOKEN        github.com/settings/tokens (needs 'models:read')
  MISTRAL_API_KEY     console.mistral.ai        (free 'experiment' tier)
  (nothing)           ollama.com                 (runs locally, no key at all)

Usage:
  python3 freellm.py "why is the sky blue?"      one-shot question
  python3 freellm.py --chat                      interactive chat
  python3 freellm.py --list                      show providers + key status
  python3 freellm.py --models                    list live OpenRouter :free models
  python3 freellm.py --provider groq "hi"        force a specific provider
  python3 freellm.py --model llama-3.1-8b-instant "hi"
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

# Order = preference when several keys are set: generous/fast free tiers first.
# Free-tier limits move around; run --list for signup links and check each
# provider's console for the numbers that apply to your key today.
PROVIDERS = {
    "groq": {
        "keys": ["GROQ_API_KEY"],
        "base": "https://api.groq.com/openai/v1",
        "model": "llama-3.3-70b-versatile",
        "signup": "https://console.groq.com",
        "note": "very fast; ~1k requests/day free",
    },
    "cerebras": {
        "keys": ["CEREBRAS_API_KEY"],
        "base": "https://api.cerebras.ai/v1",
        "model": "llama-3.3-70b",
        "signup": "https://cloud.cerebras.ai",
        "note": "~1M tokens/day free, extremely fast",
    },
    "gemini": {
        "keys": ["GEMINI_API_KEY", "GOOGLE_API_KEY"],
        "base": "https://generativelanguage.googleapis.com/v1beta/openai",
        "model": "gemini-2.5-flash",
        "signup": "https://aistudio.google.com",
        "note": "frontier-quality Flash models free daily",
    },
    "openrouter": {
        "keys": ["OPENROUTER_API_KEY"],
        "base": "https://openrouter.ai/api/v1",
        "model": None,  # picked live from the :free list; it rotates often
        "signup": "https://openrouter.ai",
        "note": "many ':free' models; ~50 requests/day free",
    },
    "nvidia": {
        "keys": ["NVIDIA_API_KEY"],
        "base": "https://integrate.api.nvidia.com/v1",
        "model": "meta/llama-3.3-70b-instruct",
        "signup": "https://build.nvidia.com",
        "note": "free credits on signup",
    },
    "github": {
        "keys": ["GITHUB_TOKEN"],
        "base": "https://models.github.ai/inference",
        "model": "openai/gpt-4o-mini",
        "signup": "https://github.com/settings/tokens",
        "note": "free with a GitHub account (PAT with models:read)",
    },
    "mistral": {
        "keys": ["MISTRAL_API_KEY"],
        "base": "https://api.mistral.ai/v1",
        "model": "mistral-small-latest",
        "signup": "https://console.mistral.ai",
        "note": "free 'experiment' tier",
    },
    "ollama": {
        "keys": [],  # local, no key
        "base": "http://localhost:11434/v1",
        "model": None,  # first locally installed model
        "signup": "https://ollama.com",
        "note": "downloaded LLM running on your own machine",
    },
    "custom": {
        "keys": ["FREELLM_API_KEY"],
        "base": None,  # from FREELLM_BASE_URL
        "model": None,  # from FREELLM_MODEL
        "signup": "-",
        "note": "any OpenAI-compatible endpoint via FREELLM_BASE_URL",
    },
}


def env_key(spec):
    for name in spec["keys"]:
        value = os.environ.get(name)
        if value:
            return value
    return None


def http_json(url, payload=None, key=None, timeout=120):
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers)
    # Corporate/OS proxies must not intercept calls to your own machine.
    if url.startswith(("http://localhost", "http://127.0.0.1")):
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        resp = opener.open(req, timeout=timeout)
    else:
        resp = urllib.request.urlopen(req, timeout=timeout)
    with resp:
        return json.loads(resp.read().decode())


def die_http(provider, err):
    try:
        body = err.read().decode(errors="replace")
        detail = json.loads(body).get("error", {})
        detail = detail.get("message", body) if isinstance(detail, dict) else body
    except Exception:
        detail = str(err)
    hints = {
        401: "key rejected — check the key and that it matches --provider",
        403: "key rejected — check the key and that it matches --provider",
        404: "model not found — free lineups rotate; try --models or --model",
        429: "rate/daily limit hit — free tiers are capped; wait or switch provider (--list)",
    }
    hint = hints.get(err.code, "")
    sys.exit("[%s] HTTP %s: %s%s" % (provider, err.code, detail.strip()[:400],
                                     ("\n  hint: " + hint) if hint else ""))


def openrouter_free_models(key):
    data = http_json("https://openrouter.ai/api/v1/models", key=key, timeout=30)
    return [m["id"] for m in data.get("data", []) if m["id"].endswith(":free")]


def pick_model(provider, spec, key):
    if spec["model"]:
        return spec["model"]
    if provider == "openrouter":
        free = openrouter_free_models(key)
        if not free:
            sys.exit("[openrouter] no ':free' models listed right now — try another provider")
        # The lineup rotates; prefer well-known families when present.
        for family in ("deepseek", "gpt-oss", "llama", "gemma", "qwen"):
            for mid in free:
                if family in mid:
                    return mid
        return free[0]
    if provider == "ollama":
        try:
            tags = http_json("http://localhost:11434/api/tags", timeout=5)
            models = [m["name"] for m in tags.get("models", [])]
        except Exception:
            sys.exit("ollama isn't running — install from https://ollama.com then:\n"
                     "  ollama pull llama3.2   (downloads a free local LLM)\n"
                     "  ollama serve")
        if not models:
            sys.exit("ollama is running but has no models — download one first:\n"
                     "  ollama pull llama3.2")
        return models[0]
    if provider == "custom":
        model = os.environ.get("FREELLM_MODEL")
        if not model:
            sys.exit("custom provider needs FREELLM_MODEL set")
        return model
    sys.exit("no default model for provider %r" % provider)


def resolve_provider(name):
    if name:
        if name not in PROVIDERS:
            sys.exit("unknown provider %r — one of: %s" % (name, ", ".join(PROVIDERS)))
        return name
    for prov, spec in PROVIDERS.items():
        if prov in ("ollama", "custom"):
            continue
        if env_key(spec):
            return prov
    if os.environ.get("FREELLM_BASE_URL"):
        return "custom"
    # Last resort: a local Ollama beats an error.
    try:
        http_json("http://localhost:11434/api/tags", timeout=3)
        return "ollama"
    except Exception:
        pass
    sys.exit(
        "No free LLM API key found. Fastest ways to get one (all free, no card):\n"
        "  1. https://console.groq.com     -> export GROQ_API_KEY=...\n"
        "  2. https://aistudio.google.com  -> export GEMINI_API_KEY=...\n"
        "  3. https://cloud.cerebras.ai    -> export CEREBRAS_API_KEY=...\n"
        "Or download a local one (no account at all): https://ollama.com\n"
        "Then rerun. Full provider list: python3 freellm.py --list"
    )


def chat_once(provider, spec, key, model, messages, temperature):
    base = os.environ.get("FREELLM_BASE_URL") if provider == "custom" else spec["base"]
    payload = {"model": model, "messages": messages, "temperature": temperature}
    try:
        data = http_json(base.rstrip("/") + "/chat/completions", payload, key)
    except urllib.error.HTTPError as err:
        die_http(provider, err)
    except urllib.error.URLError as err:
        sys.exit("[%s] network error: %s" % (provider, err.reason))
    return data["choices"][0]["message"]["content"]


def cmd_list():
    print("provider    key status   free tier")
    for prov, spec in PROVIDERS.items():
        if prov == "ollama":
            status = "no key needed"
        elif env_key(spec):
            status = "key set ✓"
        else:
            status = "no key"
        print("%-11s %-12s %s — %s" % (prov, status, spec["note"], spec["signup"]))


def main():
    ap = argparse.ArgumentParser(description="talk to a free LLM API")
    ap.add_argument("prompt", nargs="*", help="your question (omit with --chat)")
    ap.add_argument("--provider", default=os.environ.get("FREELLM_PROVIDER"),
                    help="force one of: " + ", ".join(PROVIDERS))
    ap.add_argument("--model", help="override the provider's default model")
    ap.add_argument("--system", help="optional system prompt")
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--chat", action="store_true", help="interactive chat session")
    ap.add_argument("--list", action="store_true", help="show providers and key status")
    ap.add_argument("--models", action="store_true", help="list OpenRouter ':free' models")
    args = ap.parse_args()

    if args.list:
        cmd_list()
        return
    if args.models:
        for mid in openrouter_free_models(env_key(PROVIDERS["openrouter"])):
            print(mid)
        return

    provider = resolve_provider(args.provider)
    spec = PROVIDERS[provider]
    key = env_key(spec)
    model = args.model or pick_model(provider, spec, key)
    messages = [{"role": "system", "content": args.system}] if args.system else []

    if args.chat:
        print("freellm — %s / %s (blank line or Ctrl-D to quit)" % (provider, model))
        while True:
            try:
                user = input("you> ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if not user:
                break
            messages.append({"role": "user", "content": user})
            reply = chat_once(provider, spec, key, model, messages, args.temperature)
            messages.append({"role": "assistant", "content": reply})
            print("llm> " + reply.strip() + "\n")
        return

    if not args.prompt:
        ap.error("give a prompt, or use --chat / --list / --models")
    messages.append({"role": "user", "content": " ".join(args.prompt)})
    print(chat_once(provider, spec, key, model, messages, args.temperature).strip())


if __name__ == "__main__":
    main()
