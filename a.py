import argparse
import json
import os
import random
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Literal

from google import genai
from pydantic import BaseModel

# ---------------- DEFAULT CONFIG ----------------
DEFAULT_MODEL = "gemini-3.5-flash-lite"
DEFAULT_TARGET = 3000
DEFAULT_BATCH_SIZE = 12       # ~12 debates fits safely inside 8192 output tokens at minimal thinking
DEFAULT_THINKING = "minimal"  # fastest; switch to "low" (with --batch-size 8) for deeper prose
DEFAULT_WORKERS = 3           # concurrent requests to hide network latency
DEFAULT_RPM = 14.0            # tune to just below your live AI Studio RPM cap
MAX_RETRIES = 5
OUT_FILE = Path("debates.jsonl")
STATE_FILE = Path("debates_state.json")
# ------------------------------------------------

SYSTEM_INSTRUCTION = """You generate authentic, pre-modern philosophical dialogues to train a historical philosopher language model.

STRICT RULES FOR EVERY DIALOGUE:
1. ERA LOCK (BEFORE 1900): Zero references to any technology, science, institution, country, person, slang, or event after 1899. No modern therapy speak, no corporate politeness, no buzzwords.
2. FORMAT & LENGTH: Each dialogue has 4 or 6 alternating turns starting with "seeker" and ending with "philosopher". Keep each seeker turn concise (15-40 words) and each philosopher turn sharp and dense (40-85 words). Total dialogue must stay well under 300 words.
3. REAL ARGUMENTATION: The philosopher resists agreeing passively or flattering the seeker. They expose a hidden premise, draw a vivid analogy from pre-modern life (pottery, navigation, farming, carpentry, archery, fire, seasons, law courts, architecture), ask a stinging question, or build a tight logical deduction.
4. DISTINCT VOICE: Write vivid, natural, timeless prose—avoid stiff textbook summaries or repeating the exact same stock metaphors across dialogues in the batch.
"""

TOPICS = [
    "fear of death", "free will and necessity", "anger and vengeance", "grief and loss",
    "wealth and hoarding", "illusion versus reality", "civic duty versus conscience",
    "truth and lying to spare pain", "solitude and loneliness", "envy of rivals",
    "courage in defeat", "justice when law fails", "the nature of time", "memory and regret",
    "beauty and decay", "true friendship", "lust for power", "pride and humility",
    "shame and reputation", "fate versus human effort", "limits of language",
    "the unity of the self", "pleasure versus tranquility", "war and mercy",
    "legacy and being forgotten", "sleep, dreams, and waking", "growing old",
    "gratitude amid poverty", "the weight of silence", "curiosity and forbidden knowledge",
    "meaning of suffering", "loyalty to kin versus truth", "forgiveness and weakness",
    "impermanence and change", "self-deception", "city life versus wilderness",
    "promises and oath-breaking", "art as truth or deception", "habit and character",
    "uncertainty and suspension of judgment",
]

TRADITIONS = [
    "Socratic dialectic (Plato-style cross-examination)",
    "Roman Stoicism (Seneca, Epictetus, Marcus Aurelius)",
    "Aristotelian virtue ethics and practical wisdom",
    "Advaita Vedanta and Upanishadic inquiry",
    "Early Buddhist analysis of craving and impermanence",
    "Classical Taoism (paradox and effortless action)",
    "Confucian ethics of ritual, role, and self-cultivation",
    "Spinozist rationalism (causes, necessity, and passions)",
    "Classical Pyrrhonian skepticism",
    "Kantian duty and moral autonomy",
]

SEEKER_PERSONAS = [
    "an anxious merchant", "a grieving parent", "a cynical young scholar",
    "a proud veteran soldier", "a restless farmer", "a magistrate facing a harsh verdict",
    "a sculptor hungry for fame", "a weary pilgrim", "a betrayed noble",
    "a physician doubting his craft", "an apprentice tired of discipline", "a widowed baker",
]

STYLES = [
    "exposing a contradiction via two pointed questions",
    "dismantling the seeker's claim with a reductio ad absurdum",
    "reframing the problem using a concrete artisan or nature analogy",
    "turning the seeker's own definition against them",
    "distinguishing between appearance, opinion, and true cause",
    "delivering a calm paradox that forces the seeker to rethink the premise",
]

ANACHRONISM_RE = re.compile(
    r"\b("
    r"19\d{2}|20\d{2}|"
    r"internet|computer|smartphone|cellphone|iphone|laptop|software|website|email|"
    r"algorithm|wifi|wi-fi|podcast|television|radio|cinema|movie|video|broadcast|"
    r"airplane|aeroplane|helicopter|nuclear|atomic bomb|quantum|relativity|"
    r"dna|antibiotic|penicillin|robot|rocket|satellite|world war|nazi|soviet|"
    r"united nations|freud|existentialism|social media|chatgpt|"
    r"artificial intelligence|automobile|motorcar|plastic|laser|microwave|"
    r"refrigerator|x-ray|selfie|dopamine|burnout|trauma response|therapy|toxic"
    r")\b",
    re.IGNORECASE,
)


class Turn(BaseModel):
    role: Literal["seeker", "philosopher"]
    text: str


class Debate(BaseModel):
    turns: list[Turn]


class DebateBatch(BaseModel):
    debates: list[Debate]


class RatePacer:
    """Spaces request start times evenly across threads instead of sleeping after calls."""

    def __init__(self, rpm: float):
        self.min_interval = 60.0 / max(rpm, 0.5)
        self._lock = threading.Lock()
        self._next_ts = 0.0

    def penalize(self, seconds: float):
        with self._lock:
            target = time.monotonic() + seconds
            if target > self._next_ts:
                self._next_ts = target

    def wait_turn(self, stop_event: threading.Event) -> bool:
        while not stop_event.is_set():
            with self._lock:
                now = time.monotonic()
                if now >= self._next_ts:
                    self._next_ts = now + self.min_interval
                    return True
                wait = min(self._next_ts - now, 0.5)
            stop_event.wait(wait)
        return False


def build_prompt_specs(seed: int = 42, total_needed: int = 20000):
    rng = random.Random(seed)
    specs = []
    for _ in range(total_needed):
        specs.append((
            rng.choice(TOPICS),
            rng.choice(TRADITIONS),
            rng.choice(SEEKER_PERSONAS),
            rng.choice(STYLES),
            rng.choice([4, 4, 6]),
        ))
    return specs


def format_batch_prompt(batch_specs):
    lines = [
        f"Generate exactly {len(batch_specs)} completely distinct philosophical dialogues matching these briefs:\n"
    ]
    for i, (topic, tradition, persona, style, num_turns) in enumerate(batch_specs, start=1):
        lines.append(
            f"{i}. Topic: {topic} | Lens: {tradition} | Seeker: {persona} | "
            f"Method: {style} | Exact turns: {num_turns}"
        )
    lines.append("\nReturn ONLY the JSON matching the requested schema.")
    return "\n".join(lines)


def validate_debate(turns: list[dict]) -> tuple[bool, str]:
    if len(turns) not in (4, 6):
        return False, f"turn_count={len(turns)}"
    total_words = 0
    for i, t in enumerate(turns):
        expected = "seeker" if i % 2 == 0 else "philosopher"
        if t.get("role") != expected:
            return False, "bad_role_order"
        text = (t.get("text") or "").strip()
        words = len(text.split())
        if words < 8 or words > 130:
            return False, f"turn_words={words}"
        if ANACHRONISM_RE.search(text):
            return False, "anachronism"
        total_words += words
    if total_words > 340:
        return False, f"total_words={total_words}"
    return True, "ok"


def count_existing_lines(path: Path) -> int:
    if not path.exists():
        return 0
    with path.open("r", encoding="utf-8") as f:
        return sum(1 for line in f if line.strip())


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"batch_cursor": 0, "accepted": 0, "rejected": 0}


def save_state(state: dict):
    STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")


def classify_error(exc: Exception) -> str:
    msg = str(exc).lower()
    code = getattr(exc, "status_code", None)
    if code == 429 or "429" in msg or "resource_exhausted" in msg or "rate limit" in msg:
        if any(k in msg for k in ("per_day", "perday", "per day", "requestsperday", "rpd")):
            return "daily_quota"
        return "rate_limit"
    if code in (500, 502, 503, 504) or any(
        k in msg for k in ("500", "502", "503", "504", "timeout", "timed out", "connection", "unavailable")
    ):
        return "transient"
    return "other"


def maybe_upload_to_hf(repo_id: str):
    hf_token = os.environ.get("HF_TOKEN", "").strip()
    if not hf_token:
        hf_token = input("Paste HF Write token (or leave blank to skip upload): ").strip()
    if not hf_token:
        print("Skipping Hugging Face upload.")
        return
    from huggingface_hub import HfApi

    api = HfApi(token=hf_token)
    api.upload_file(
        path_or_fileobj=str(OUT_FILE),
        path_in_repo="debates.jsonl",
        repo_id=repo_id,
        repo_type="dataset",
    )
    print(f"Uploaded {OUT_FILE} to https://huggingface.co/datasets/{repo_id}")


def main():
    parser = argparse.ArgumentParser(description="Fast concurrent pre-1900 debates.jsonl generator.")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--target", type=int, default=DEFAULT_TARGET)
    parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE)
    parser.add_argument("--thinking", default=DEFAULT_THINKING, choices=["minimal", "low", "medium", "high"])
    parser.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
    parser.add_argument("--rpm", type=float, default=DEFAULT_RPM, help="Max request starts per minute")
    parser.add_argument("--upload-repo", default="", help="Optional HF repo, e.g. tumaki/phos")
    args = parser.parse_args()

    api_key = "AQ.Ab8RN6LYWscIWpfuIGuDMps-6otXIdJKltG1t9y_ZfK5MxXi4Q"
    if not api_key:
        from getpass import getpass
        api_key = getpass("Enter your Google AI Studio GEMINI_API_KEY: ").strip()
    if not api_key:
        print("No API key provided. Exiting.")
        sys.exit(1)

    schema = DebateBatch.model_json_schema()
    state = load_state()
    existing = count_existing_lines(OUT_FILE)
    state["accepted"] = existing

    if existing >= args.target:
        print(f"Already have {existing} debates in {OUT_FILE} (target={args.target}).")
        if args.upload_repo:
            maybe_upload_to_hf(args.upload_repo)
        return

    all_specs = build_prompt_specs(seed=42, total_needed=max(30000, args.target * 4))
    next_cursor = state["batch_cursor"]
    state_lock = threading.Lock()
    stop_event = threading.Event()
    quota_hit = threading.Event()
    pacer = RatePacer(args.rpm)
    thread_local = threading.local()

    def get_client():
        if not hasattr(thread_local, "client"):
            thread_local.client = genai.Client(api_key=api_key)
        return thread_local.client

    def pull_batch():
        nonlocal next_cursor
        with state_lock:
            if state["accepted"] >= args.target or stop_event.is_set():
                return None, 0
            start = next_cursor
            end = start + args.batch_size
            next_cursor = end
            if end > len(all_specs):
                all_specs.extend(build_prompt_specs(seed=42 + end, total_needed=10000))
            return all_specs[start:end], end

    def call_batch(prompt: str):
        client = get_client()
        for attempt in range(MAX_RETRIES):
            if not pacer.wait_turn(stop_event):
                return None
            try:
                interaction = client.interactions.create(
                    model=args.model,
                    system_instruction=SYSTEM_INSTRUCTION,
                    input=prompt,
                    generation_config={
                        "thinking_level": args.thinking,
                        "max_output_tokens": 8192,
                    },
                    response_format={
                        "type": "text",
                        "mime_type": "application/json",
                        "schema": schema,
                    },
                )
                raw_text = interaction.output_text
                if not raw_text:
                    raise ValueError("Empty output_text returned.")
                return DebateBatch.model_validate_json(raw_text)
            except Exception as exc:
                kind = classify_error(exc)
                if kind == "daily_quota":
                    quota_hit.set()
                    stop_event.set()
                    return None
                if kind == "rate_limit":
                    wait = min(120.0, 12.0 * (2 ** attempt)) + random.uniform(1.0, 4.0)
                    pacer.penalize(wait)
                    print(f"  [429] Shared pause {wait:.1f}s (attempt {attempt + 1}/{MAX_RETRIES})", flush=True)
                elif kind == "transient" or isinstance(exc, (ValueError, json.JSONDecodeError)):
                    wait = min(30.0, 3.0 * (2 ** attempt)) + random.uniform(0.5, 2.0)
                    print(f"  [{type(exc).__name__}] Retry in {wait:.1f}s: {str(exc)[:110]}", flush=True)
                    stop_event.wait(wait)
                else:
                    print(f"  [ERROR] {type(exc).__name__}: {str(exc)[:160]}", flush=True)
                    return None
        return None

    print(
        f"Starting/resuming: model={args.model} | saved={existing}/{args.target} | "
        f"batch={args.batch_size} | thinking={args.thinking} | workers={args.workers} | rpm={args.rpm}"
    )
    t_start = time.time()
    added_this_run = 0

    with OUT_FILE.open("a", encoding="utf-8") as out_f:
        def worker():
            nonlocal added_this_run
            while not stop_event.is_set():
                batch_specs, batch_end = pull_batch()
                if not batch_specs:
                    return
                t_req = time.time()
                batch = call_batch(format_batch_prompt(batch_specs))
                if stop_event.is_set():
                    return
                if batch is None:
                    with state_lock:
                        state["batch_cursor"] = max(state["batch_cursor"], batch_end)
                        save_state(state)
                    continue

                added_here = 0
                rej = {}
                lines_to_write = []
                for debate in batch.debates:
                    turns = [{"role": t.role, "text": t.text.strip()} for t in debate.turns]
                    ok, reason = validate_debate(turns)
                    if ok:
                        lines_to_write.append(json.dumps({"turns": turns}, ensure_ascii=False) + "\n")
                    else:
                        rej[reason] = rej.get(reason, 0) + 1

                with state_lock:
                    room = max(0, args.target - state["accepted"])
                    to_save = lines_to_write[:room]
                    if to_save:
                        out_f.writelines(to_save)
                        out_f.flush()
                    added_here = len(to_save)
                    added_this_run += added_here
                    state["accepted"] += added_here
                    state["rejected"] += sum(rej.values())
                    state["batch_cursor"] = max(state["batch_cursor"], batch_end)
                    save_state(state)

                    elapsed_min = max((time.time() - t_start) / 60.0, 1e-6)
                    rate = added_this_run / elapsed_min
                    eta = (args.target - state["accepted"]) / rate if rate > 0 else 0
                    rej_str = f" | rej={rej}" if rej else ""
                    print(
                        f"[{state['accepted']:4d}/{args.target}] +{added_here}/{len(batch.debates)}{rej_str} | "
                        f"call={time.time()-t_req:.1f}s | {rate:.0f}/min | ETA {eta:.1f}m",
                        flush=True,
                    )
                    if state["accepted"] >= args.target:
                        stop_event.set()

        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = [pool.submit(worker) for _ in range(args.workers)]
            try:
                while any(not f.done() for f in futures):
                    time.sleep(0.2)
            except KeyboardInterrupt:
                print("\nInterrupted—stopping workers cleanly and keeping saved progress...", flush=True)
                stop_event.set()
            for f in futures:
                try:
                    f.result()
                except Exception as exc:
                    print(f"Worker error: {exc}", flush=True)

    if quota_hit.is_set():
        print("\nDaily free-tier quota reached. Progress is saved—re-run later to resume.")
        return

    print(f"\nSaved {state['accepted']} debates to {OUT_FILE} (rejected={state['rejected']}).")
    if state["accepted"] >= args.target and args.upload_repo:
        maybe_upload_to_hf(args.upload_repo)


if __name__ == "__main__":
    main()