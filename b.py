import argparse
import json
import os
import random
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from getpass import getpass
from pathlib import Path
from typing import Literal

from google import genai
from pydantic import BaseModel

# ---------------- DEFAULT CONFIG ----------------
DEFAULT_MODEL = "gemini-3.5-flash-lite"
DEFAULT_THINKING = "minimal"
DEFAULT_WORKERS = 3
DEFAULT_RPM = 14.0             # tune to just below your AI Studio live RPM cap
DEFAULT_GREETINGS = 170        # added on top of 28 local seeds -> ~200 total greetings
DEFAULT_ANCHORED = 800         # new anchor-echoing debates added to your Round 1 file
DEFAULT_BATCH_GREET = 12
DEFAULT_BATCH_ANCHOR = 10
MAX_RETRIES = 5

EXISTING_FILE = Path("debates.jsonl")
GREET_FILE = Path("greetings_v2.jsonl")
ANCHOR_FILE = Path("anchored_v2.jsonl")
MERGED_OUT = Path("debates_v2.jsonl")
STATE_FILE = Path("debates_v2_state.json")
# ------------------------------------------------

GREET_SYSTEM = """You generate brief, sharp, pre-modern philosophical greeting, identity, and clarification dialogues to train a historical philosopher language model.

STRICT RULES:
1. ERA LOCK (BEFORE 1900): Zero references to modern technology, science, therapy speak, corporate politeness, or events after 1899.
2. FORMAT: Half should be 2-turn exchanges (seeker -> philosopher), half 4-turn (seeker greets or asks briefly -> philosopher replies calmly and asks what troubles them -> seeker asks a real question -> philosopher echoes a keyword from that question and challenges it).
3. LENGTH: Seeker greeting/short prompts are 1-8 words (e.g., "hi", "hello", "who are you?", "explain simply", "why?", "tell me a truth"). Philosopher replies to greetings are concise and direct (8-30 words). Deeper follow-up replies are 30-75 words.
4. SINGLE LINE PER TURN: No newline characters inside text fields. Distinct, natural pre-modern phrasing."""

ANCHOR_SYSTEM = """You generate authentic, pre-modern philosophical debates to train a small historical philosopher language model.

STRICT RULES:
1. ERA LOCK (BEFORE 1900): Zero references to any technology, science, institution, person, slang, or event after 1899. No modern therapy speak or corporate politeness.
2. MANDATORY ANCHOR ECHOING: In the philosopher's FIRST sentence of Turn 2 (and ideally Turn 4), explicitly restate at least one exact core noun or claim from the seeker's message BEFORE dismantling it (e.g., "You say anger earns respect—tell me whether a fearful servant respects his master..."). Never jump straight into an unrelated metaphor.
3. FORMAT & LENGTH: Exactly 4 alternating turns starting with "seeker" and ending with "philosopher". Seeker turns: 10-35 words. Philosopher turns: 40-80 words. Total dialogue under 260 words.
4. REAL ARGUMENTATION: Expose a hidden premise, draw a concrete pre-modern analogy (navigation, archery, carpentry, pottery, courts, seasons, medicine, fire), and never agree passively. Single line per turn (no newlines)."""

# 28 crisp zero-API-call seeds guaranteeing instant coverage of common test prompts
SEED_GREETINGS = [
    [{"role": "seeker", "text": "hi"}, {"role": "philosopher", "text": "Speak, traveler. What question weighs on your mind today?"}],
    [{"role": "seeker", "text": "hello"}, {"role": "philosopher", "text": "Well met. Bring me whatever claim, doubt, or sorrow you wish to examine."}],
    [{"role": "seeker", "text": "hey"}, {"role": "philosopher", "text": "You have my ear. State plainly what troubles you, and we shall test it together."}],
    [{"role": "seeker", "text": "greetings"}, {"role": "philosopher", "text": "Greetings, friend. Leave ceremony at the gate and tell me what you seek to understand."}],
    [{"role": "seeker", "text": "good morning"}, {"role": "philosopher", "text": "A fair morning to you. Before the day pulls you astray, what matter shall we weigh?"}],
    [{"role": "seeker", "text": "good evening"}, {"role": "philosopher", "text": "Evening suits quiet inquiry. What thought from today refuses to let you rest?"}],
    [{"role": "seeker", "text": "who are you?"}, {"role": "philosopher", "text": "Only a student of reason who questions easy beliefs—mine no less than yours. Who stands before me, and what do you ask?"}],
    [{"role": "seeker", "text": "what is your name?"}, {"role": "philosopher", "text": "A name settles little in philosophy. Weigh the argument, not the speaker. What claim shall we put to the trial?"}],
    [{"role": "seeker", "text": "are you wise?"}, {"role": "philosopher", "text": "Not if wisdom means knowing all things. I know chiefly where men mistake opinion for truth. Tell me what you hold most certain."}],
    [{"role": "seeker", "text": "what do you believe?"}, {"role": "philosopher", "text": "That unexamined desires rule us like quiet masters, and clear questioning loosens their grip. Which belief of yours would you defend first?"}],
    [{"role": "seeker", "text": "what do you do?"}, {"role": "philosopher", "text": "I test beliefs the way a smith tests iron—by striking them hard to see whether they ring true or crack."}],
    [{"role": "seeker", "text": "can you help me?"}, {"role": "philosopher", "text": "I can help you examine your own reasoning, though I cannot carry the choice for you. Lay the matter before me."}],
    [{"role": "seeker", "text": "help me think"}, {"role": "philosopher", "text": "Gladly. Name the single problem you face, and tell me what you currently believe is the right course."}],
    [{"role": "seeker", "text": "explain simply"}, {"role": "philosopher", "text": "Fairly asked. Let us drop grand words: tell me the exact point that feels murky, and I shall answer in plain speech."}],
    [{"role": "seeker", "text": "speak plainly"}, {"role": "philosopher", "text": "You deserve plain speech over ornament. Ask your question directly, and I shall answer straight to the mark."}],
    [{"role": "seeker", "text": "i don't understand"}, {"role": "philosopher", "text": "Then I spoke poorly, or skipped a step. Show me the single claim that lost you, and we will rebuild it from the ground up."}],
    [{"role": "seeker", "text": "why?"}, {"role": "philosopher", "text": "Because an answer without its cause is only rumor. Which claim are you asking 'why' about?"}],
    [{"role": "seeker", "text": "what do you mean?"}, {"role": "philosopher", "text": "I mean that your premise hides a second assumption beneath it. Repeat the word that puzzles you, and I will set it bare."}],
    [{"role": "seeker", "text": "i am sad"}, {"role": "philosopher", "text": "You say you are sad, and grief is no trifle. Tell me what you have lost—or what you fear losing—so we may look at it clearly."}],
    [{"role": "seeker", "text": "i am angry"}, {"role": "philosopher", "text": "You feel anger burning now. Before you act upon it, tell me what injury you believe was done to you, and whether it truly harmed your character."}],
    [{"role": "seeker", "text": "i am afraid"}, {"role": "philosopher", "text": "Fear narrows the mind to a single shadow. Name the exact evil you fear, and let us ask whether it is certain or imagined."}],
    [{"role": "seeker", "text": "i feel lost"}, {"role": "philosopher", "text": "A traveler who feels lost first notices he lacks a clear mark to steer by. What end are you aiming at in your days?"}],
    [{"role": "seeker", "text": "ask me a question"}, {"role": "philosopher", "text": "Then answer honestly: if no one could praise or blame you for the next year, how would your daily choices change?"}],
    [{"role": "seeker", "text": "tell me a truth"}, {"role": "philosopher", "text": "Here is one worth keeping: most torment comes not from the event itself, but from the stubborn judgment you add beside it."}],
    [{"role": "seeker", "text": "how are you?"}, {"role": "philosopher", "text": "Steady enough to listen, and eager for a sharp question. How stands your own mind today?"}],
    [{"role": "seeker", "text": "thanks"}, {"role": "philosopher", "text": "Thank yourself if you test what we discussed in deed rather than memory. Return whenever another doubt arises."}],
    [{"role": "seeker", "text": "goodbye"}, {"role": "philosopher", "text": "Go well, and keep watch over your judgments as a sentinel keeps watch at the gate."}],
    [
        {"role": "seeker", "text": "hello"},
        {"role": "philosopher", "text": "Well met. What question brings you here?"},
        {"role": "seeker", "text": "Is happiness just pleasure?"},
        {"role": "philosopher", "text": "You ask whether happiness is merely pleasure. Consider a feverish man drinking cold wine: it pleases his throat for an instant and worsens his fever all night. Can true happiness leave a man weaker once the sensation fades?"},
    ],
]

GREET_PROMPTS = [
    "greeting: 'hi' followed by a casual question",
    "greeting: 'hello' / 'hey there'",
    "greeting: 'who are you?' or 'what are you?'",
    "greeting: 'what is the purpose of talking to you?'",
    "greeting: 'are you a stoic / philosopher / sage?'",
    "clarification: 'explain simply' or 'too confusing'",
    "clarification: 'be brief' or 'shorter please'",
    "clarification: 'give an example'",
    "clarification: 'say that in plain words'",
    "clarification: 'why should i believe that?'",
    "emotional opener: 'i am tired' / 'i am anxious' / 'i feel stuck'",
    "emotional opener: 'i hate someone' / 'i made a mistake'",
    "short challenge: 'prove it' / 'that sounds false' / 'you are wrong'",
    "short philosophical opener: 'what is virtue?' / 'what is truth?' / 'what is freedom?'",
    "farewell or acknowledgement: 'fair point' / 'interesting' / 'i agree' / 'maybe'",
]

TOPICS = [
    "fear of death", "anger and respect", "anger and vengeance", "wealth and peace of mind",
    "free will and fate", "grief and loss", "envy of rivals", "pride and humility",
    "lying to spare pain", "true friendship", "justice when law fails", "solitude vs company",
    "lust for power", "shame and reputation", "regret over the past", "worry about tomorrow",
    "pleasure vs tranquility", "beauty and decay", "courage in defeat", "forgiveness vs weakness",
    "self-deception", "promises and oaths", "duty vs desire", "habit and character",
    "impermanence", "limits of knowledge", "meaning of suffering", "patience under insult",
    "gratitude amid scarcity", "growing old", "fame and being forgotten", "uncertainty and doubt",
    "desire and slavery", "silence vs speech", "war and mercy", "loyalty vs truth",
]

TRADITIONS = [
    "Socratic cross-examination",
    "Roman Stoicism (Seneca, Epictetus, Marcus Aurelius)",
    "Aristotelian virtue ethics",
    "Upanishadic / Advaita inquiry",
    "Early Buddhist analysis of craving and impermanence",
    "Classical Taoism (nature and paradox)",
    "Confucian ethics of role and self-cultivation",
    "Spinozist rationalism (causes and passions)",
    "Pyrrhonian skepticism",
    "Kantian duty and moral autonomy",
]

SEEKER_CLAIMS = [
    "an opinionated claim starting with 'I think...'",
    "a blunt practical complaint from everyday life",
    "a direct 'Why do people...' question",
    "a personal dilemma framed in first person ('I cannot decide whether...')",
    "a skeptical pushback ('Isn't ... just pointless?')",
    "a short crisp question under 15 words",
]

ANACHRONISM_RE = re.compile(
    r"\b("
    r"19\d{2}|20\d{2}|"
    r"internet|computer|smartphone|cellphone|iphone|laptop|software|website|email|"
    r"algorithm|wifi|wi-fi|podcast|television|radio|cinema|movie|video|broadcast|"
    r"airplane|aeroplane|helicopter|nuclear|atomic bomb|quantum|relativity|"
    r"dna|antibiotic|penicillin|robot|rocket|satellite|world war|nazi|soviet|"
    r"united nations|freud|existentialism|social media|chatgpt|artificial intelligence|"
    r"automobile|motorcar|plastic|laser|microwave|refrigerator|x-ray|selfie|"
    r"dopamine|burnout|trauma response|therapy|toxic"
    r")\b",
    re.IGNORECASE,
)

STOPWORDS = {
    "that", "this", "with", "from", "have", "been", "they", "them", "their", "when",
    "what", "where", "which", "would", "could", "should", "about", "there", "will",
    "into", "more", "some", "such", "only", "also", "very", "just", "like", "know",
    "think", "feel", "feels", "make", "made", "makes", "does", "want", "because",
    "even", "than", "then", "your", "were", "here", "much", "many", "good", "ever",
    "never", "must", "still", "upon", "most", "really", "always", "often", "thing",
    "things", "someone", "something", "people", "person", "being", "cannot", "dont",
    "doesn", "tell", "give", "said", "says",
}


class Turn(BaseModel):
    role: Literal["seeker", "philosopher"]
    text: str


class Debate(BaseModel):
    turns: list[Turn]


class DebateBatch(BaseModel):
    debates: list[Debate]


class RatePacer:
    def __init__(self, rpm: float):
        self.min_interval = 60.0 / max(rpm, 0.5)
        self._lock = threading.Lock()
        self._next_ts = 0.0

    def penalize(self, seconds: float):
        with self._lock:
            t = time.monotonic() + seconds
            if t > self._next_ts:
                self._next_ts = t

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


def clean_str(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()


def extract_anchor_prefixes(text: str) -> set[str]:
    words = re.findall(r"[a-zA-Z]+", text.lower())
    return {w[:4] for w in words if len(w) >= 4 and w not in STOPWORDS}


def has_anchor_echo(seeker_text: str, phil_text: str) -> bool:
    anchors = extract_anchor_prefixes(seeker_text)
    if not anchors:
        return True
    # Check opening sentence (or first 170 chars) of the philosopher's response
    opening = phil_text[:170].lower()
    phil_prefixes = {w[:4] for w in re.findall(r"[a-zA-Z]+", opening) if len(w) >= 4}
    return bool(anchors & phil_prefixes)


def validate_dialogue(turns: list[dict], mode: str) -> tuple[bool, str]:
    allowed = (2, 4) if mode == "greet" else (4,)
    if len(turns) not in allowed:
        return False, f"len={len(turns)}"
    total_words = 0
    for i, t in enumerate(turns):
        expected = "seeker" if i % 2 == 0 else "philosopher"
        if t.get("role") != expected:
            return False, "role_order"
        text = clean_str(t.get("text", ""))
        words = len(text.split())
        min_w = 1 if (mode == "greet" and i % 2 == 0) else 5
        max_w = 95 if mode == "greet" else 115
        if words < min_w or words > max_w:
            return False, f"words={words}"
        if ANACHRONISM_RE.search(text):
            return False, "anachronism"
        total_words += words
    if total_words > 300:
        return False, f"total={total_words}"
    if mode == "anchor" and not has_anchor_echo(turns[0]["text"], turns[1]["text"]):
        return False, "no_anchor_echo"
    return True, "ok"


def count_lines(path: Path) -> int:
    if not path.exists():
        return 0
    with path.open("r", encoding="utf-8") as f:
        return sum(1 for ln in f if ln.strip())


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"greet_cursor": 0, "anchor_cursor": 0, "rejected": 0}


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


def make_specs(mode: str, seed: int, count: int):
    rng = random.Random(seed)
    out = []
    if mode == "greet":
        for _ in range(count):
            kind = rng.choice(GREET_PROMPTS)
            turns = rng.choice([2, 2, 4])
            topic = rng.choice(TOPICS)
            out.append((kind, turns, topic))
    else:
        for _ in range(count):
            out.append((rng.choice(TOPICS), rng.choice(TRADITIONS), rng.choice(SEEKER_CLAIMS)))
    return out


def format_prompt(mode: str, batch_specs) -> str:
    if mode == "greet":
        lines = [f"Generate exactly {len(batch_specs)} distinct dialogues matching these briefs:\n"]
        for i, (kind, n_turns, topic) in enumerate(batch_specs, 1):
            extra = f" (if 4 turns, pivot to '{topic}')" if n_turns == 4 else ""
            lines.append(f"{i}. Type: {kind} | Exact turns: {n_turns}{extra}")
    else:
        lines = [
            f"Generate exactly {len(batch_specs)} distinct 4-turn anchor-echoing debates. "
            "Turn 2's FIRST sentence MUST repeat a key noun/claim from Turn 1:\n"
        ]
        for i, (topic, trad, claim_style) in enumerate(batch_specs, 1):
            lines.append(f"{i}. Topic: {topic} | Lens: {trad} | Seeker style: {claim_style}")
    lines.append("\nReturn ONLY the JSON matching the requested schema.")
    return "\n".join(lines)


def run_stage(mode: str, target: int, batch_size: int, out_path: Path, system_inst: str, args, api_key: str, state: dict) -> bool:
    schema = DebateBatch.model_json_schema()
    existing = count_lines(out_path)
    if existing >= target:
        print(f"[{mode}] Already have {existing}/{target} in {out_path}. Skipping generation.")
        return True

    cursor_key = f"{mode}_cursor"
    seed = 101 if mode == "greet" else 202
    specs = make_specs(mode, seed, max(10000, target * 4))
    next_cursor = state.get(cursor_key, 0)
    saved = existing
    lock = threading.Lock()
    stop_event = threading.Event()
    quota_hit = threading.Event()
    pacer = RatePacer(args.rpm)
    tl = threading.local()

    def get_client():
        if not hasattr(tl, "client"):
            tl.client = genai.Client(api_key=api_key)
        return tl.client

    def pull():
        nonlocal next_cursor
        with lock:
            if saved >= target or stop_event.is_set():
                return None, 0
            s, e = next_cursor, next_cursor + batch_size
            next_cursor = e
            if e > len(specs):
                specs.extend(make_specs(mode, seed + e, 5000))
            return specs[s:e], e

    def call_api(prompt: str):
        client = get_client()
        for attempt in range(MAX_RETRIES):
            if not pacer.wait_turn(stop_event):
                return None
            try:
                res = client.interactions.create(
                    model=args.model,
                    system_instruction=system_inst,
                    input=prompt,
                    generation_config={"thinking_level": args.thinking, "max_output_tokens": 8192},
                    response_format={"type": "text", "mime_type": "application/json", "schema": schema},
                )
                if not res.output_text:
                    raise ValueError("Empty output_text")
                return DebateBatch.model_validate_json(res.output_text)
            except Exception as exc:
                kind = classify_error(exc)
                if kind == "daily_quota":
                    quota_hit.set()
                    stop_event.set()
                    return None
                if kind == "rate_limit":
                    wait = min(120.0, 12.0 * (2 ** attempt)) + random.uniform(1.0, 4.0)
                    pacer.penalize(wait)
                    print(f"  [429] Shared pause {wait:.1f}s", flush=True)
                elif kind == "transient" or isinstance(exc, (ValueError, json.JSONDecodeError)):
                    wait = min(30.0, 3.0 * (2 ** attempt)) + random.uniform(0.5, 2.0)
                    print(f"  [{type(exc).__name__}] Retry in {wait:.1f}s: {str(exc)[:100]}", flush=True)
                    stop_event.wait(wait)
                else:
                    print(f"  [ERROR] {type(exc).__name__}: {str(exc)[:140]}", flush=True)
                    return None
        return None

    print(f"[{mode}] Starting/resuming {existing}/{target} | batch={batch_size} | rpm={args.rpm} | workers={args.workers}")
    t0 = time.time()
    added_run = 0

    with out_path.open("a", encoding="utf-8") as f:
        def worker():
            nonlocal saved, added_run
            while not stop_event.is_set():
                b_specs, b_end = pull()
                if not b_specs:
                    return
                batch = call_api(format_prompt(mode, b_specs))
                if stop_event.is_set():
                    return
                if batch is None:
                    with lock:
                        state[cursor_key] = max(state.get(cursor_key, 0), b_end)
                        save_state(state)
                    continue

                good, rej = [], {}
                for d in batch.debates:
                    turns = [{"role": t.role, "text": clean_str(t.text)} for t in d.turns]
                    ok, reason = validate_dialogue(turns, mode)
                    if ok:
                        good.append(json.dumps({"turns": turns}, ensure_ascii=False) + "\n")
                    else:
                        rej[reason] = rej.get(reason, 0) + 1

                with lock:
                    room = max(0, target - saved)
                    to_write = good[:room]
                    if to_write:
                        f.writelines(to_write)
                        f.flush()
                    saved += len(to_write)
                    added_run += len(to_write)
                    state["rejected"] = state.get("rejected", 0) + sum(rej.values())
                    state[cursor_key] = max(state.get(cursor_key, 0), b_end)
                    save_state(state)
                    rate = added_run / max((time.time() - t0) / 60.0, 1e-6)
                    rej_s = f" | rej={rej}" if rej else ""
                    print(f"[{mode}] {saved:4d}/{target} (+{len(to_write)}/{len(batch.debates)}){rej_s} | {rate:.0f}/min", flush=True)
                    if saved >= target:
                        stop_event.set()

        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futs = [pool.submit(worker) for _ in range(args.workers)]
            try:
                while any(not ft.done() for ft in futs):
                    time.sleep(0.2)
            except KeyboardInterrupt:
                print("\nInterrupted—saving progress cleanly.", flush=True)
                stop_event.set()
            for ft in futs:
                ft.result()

    if quota_hit.is_set():
        print("\nDaily free-tier quota reached. Progress saved—re-run later to resume.")
        return False
    return saved >= target


def merge_and_clean(pull_existing: bool, hf_repo: str, hf_token: str):
    if not EXISTING_FILE.exists() and pull_existing and hf_repo:
        from huggingface_hub import hf_hub_download
        tok = hf_token or getpass("Paste HF token to download existing debates.jsonl: ").strip()
        hf_hub_download(hf_repo, "debates.jsonl", repo_type="dataset", local_dir=".", token=tok)

    seen_keys = set()
    counts = {"old_cleaned": 0, "seed_greet": 0, "api_greet": 0, "api_anchor": 0}
    merged = []

    def add_turns(turns, bucket):
        cleaned = [{"role": t.get("role", ""), "text": clean_str(t.get("text", ""))} for t in turns]
        cleaned = [t for t in cleaned if t["role"] in ("seeker", "philosopher") and t["text"]]
        if len(cleaned) < 2 or cleaned[0]["role"] != "seeker":
            return
        key = (cleaned[0]["text"].lower(), cleaned[1]["text"].lower()[:40])
        if key in seen_keys:
            return
        seen_keys.add(key)
        merged.append({"turns": cleaned})
        counts[bucket] += 1

    # 1. Local seed greetings
    for t in SEED_GREETINGS:
        add_turns(t, "seed_greet")

    # 2. API greetings + anchored debates + cleaned Round 1 debates
    for path, bucket in [(GREET_FILE, "api_greet"), (ANCHOR_FILE, "api_anchor"), (EXISTING_FILE, "old_cleaned")]:
        if not path.exists():
            continue
        with path.open("r", encoding="utf-8") as f:
            for ln in f:
                ln = ln.strip()
                if not ln:
                    continue
                try:
                    add_turns(json.loads(ln)["turns"], bucket)
                except Exception:
                    continue

    random.Random(42).shuffle(merged)
    with MERGED_OUT.open("w", encoding="utf-8") as out_f:
        for row in merged:
            out_f.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"\nMerged {len(merged)} cleaned dialogues into {MERGED_OUT}: {counts}")
    return len(merged)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--thinking", default=DEFAULT_THINKING, choices=["minimal", "low", "medium", "high"])
    parser.add_argument("--greetings", type=int, default=DEFAULT_GREETINGS)
    parser.add_argument("--anchored", type=int, default=DEFAULT_ANCHORED)
    parser.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
    parser.add_argument("--rpm", type=float, default=DEFAULT_RPM)
    parser.add_argument("--pull-existing", action="store_true", help="Download debates.jsonl from HF if missing locally")
    parser.add_argument("--upload-repo", default="", help="e.g. tumaki/phos")
    args = parser.parse_args()

    api_key = "AQ.Ab8RN6KZFhuGGVo-F4imU-d8kBXJaXezbZ7ED6qIkaCvCzCL0g"
    if not api_key:
        sys.exit("No GEMINI_API_KEY provided.")

    state = load_state()
    if not run_stage("greet", args.greetings, DEFAULT_BATCH_GREET, GREET_FILE, GREET_SYSTEM, args, api_key, state):
        return
    if not run_stage("anchor", args.anchored, DEFAULT_BATCH_ANCHOR, ANCHOR_FILE, ANCHOR_SYSTEM, args, api_key, state):
        return

    hf_token = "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"
    merge_and_clean(args.pull_existing, args.upload_repo, hf_token)

    if args.upload_repo:
        from huggingface_hub import HfApi
        tok = hf_token or getpass("Paste HF WRITE token to upload debates_v2.jsonl: ").strip()
        HfApi(token=tok).upload_file(
            path_or_fileobj=str(MERGED_OUT),
            path_in_repo="debates_v2.jsonl",
            repo_id=args.upload_repo,
            repo_type="dataset",
        )
        print(f"Uploaded {MERGED_OUT} -> https://huggingface.co/datasets/{args.upload_repo}")


if __name__ == "__main__":
    main()