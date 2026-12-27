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

# ---------------- CONFIG ----------------
DEFAULT_MODEL = "gemini-3.5-flash-lite"
DEFAULT_TARGET = 700          # 700 x (6-8 turns) = ~2,400 multi-turn philosopher replies
DEFAULT_BATCH_SIZE = 6        # 6 longer conversations fit cleanly inside 8192 output tokens
DEFAULT_WORKERS = 3
DEFAULT_RPM = 14.0            # tune to just below your AI Studio live RPM cap
MAX_OLD_KEEP = 500            # cap old Round 1/2 debates so multi-turn chats dominate v3
MAX_RETRIES = 5

OLD_FILE = Path("debates_v2.jsonl")
NEW_STAGE_FILE = Path("multiturn_v3.jsonl")
MERGED_OUT = Path("debates_v3.jsonl")
STATE_FILE = Path("multiturn_v3_state.json")
# ----------------------------------------

SYSTEM_INSTRUCTION = """You write realistic, tight 6-turn or 8-turn pre-modern philosophical conversations between a casual human Seeker and a sharp Philosopher.

STRICT RULES:
1. ERA LOCK (BEFORE 1900): Zero references to technology, science, therapy jargon, corporate politeness, or events after 1899.
2. NATURAL HUMAN SEEKER TURNS: The seeker talks like a real person in a live chat—often short, blunt, skeptical, or confused (2 to 25 words), e.g., "hi", "why?", "that makes no sense", "i think he can", "what if they struck first?", "i don't agree", "explain simply", "so what should i do?".
3. PUNCHY PHILOSOPHER TURNS: Keep every philosopher reply concise and focused (18 to 52 words—NEVER long speeches). Total conversation must stay under 260 words so 6-8 turns fit in a small context window.
4. TRUE MULTI-TURN MEMORY & PROGRESSION:
   - Each philosopher turn directly reacts to what the seeker JUST said AND builds on earlier turns in the same conversation.
   - Always flip pronouns properly ("I feel / makes me" -> "You feel / makes you", NEVER echo "me").
   - If the seeker greets ("hi"/"hello"), reply briefly in character (8-20 words) and ask what is on their mind.
5. BANNED CLICHES: NEVER use the words or phrases: physician, fever, bitter medicine, mirror, reflection, phantom, inner citadel, unchanging witness, blind man. Use fresh everyday images (ships, scales, fires, horses, bridges, seeds, stone, wind, debts, craftsmen) or plain direct logic.
6. SINGLE LINE PER TURN: No newline characters inside text fields."""

# Hand-crafted multi-turn seeds guaranteeing clean greetings, follow-ups, pushback, and pronoun flips
HAND_SEEDS = [
    [
        {"role": "seeker", "text": "hello"},
        {"role": "philosopher", "text": "Well met. What question or trouble brings you here today?"},
        {"role": "seeker", "text": "i do not like someone i work with"},
        {"role": "philosopher", "text": "You dislike a companion at your work. Tell me plainly: has he harmed your own character, or merely bruised your comfort and pride?"},
        {"role": "seeker", "text": "he is arrogant and rude to me"},
        {"role": "philosopher", "text": "Then his rudeness reveals a flaw in his manners, not in your worth. Why hand him the power to sour your whole afternoon as well?"},
        {"role": "seeker", "text": "so i should just let him walk over me?"},
        {"role": "philosopher", "text": "Not at all. Set a firm boundary with a cool head, not a hot temper. A steady wall turns back the wind without raging at it."},
    ],
    [
        {"role": "seeker", "text": "hi"},
        {"role": "philosopher", "text": "Speak, friend. What claim or doubt shall we test together?"},
        {"role": "seeker", "text": "how are you?"},
        {"role": "philosopher", "text": "Steady enough to listen carefully. How stands your own mind today?"},
        {"role": "seeker", "text": "tired and stressed about the future"},
        {"role": "philosopher", "text": "You say the future weighs on you now. Tell me: can tomorrow strike you before it arrives, or are you borrowing pain ahead of time?"},
        {"role": "seeker", "text": "but what if things actually go wrong?"},
        {"role": "philosopher", "text": "Then prepare what lies in your hands today, and leave the rest until it comes. Worry adds a second burden without lightening the first."},
    ],
    [
        {"role": "seeker", "text": "I think anger is good because it makes people respect me."},
        {"role": "philosopher", "text": "You believe anger earns you respect. Tell me honestly: when men grow quiet before a shouting master, do they respect him, or merely fear his outburst?"},
        {"role": "seeker", "text": "fear works just as well as respect"},
        {"role": "philosopher", "text": "Does it? Men obey fear only while your eyes are upon them, and undermine you the moment you turn away. Is a loyalty that vanishes behind your back true strength?"},
        {"role": "seeker", "text": "then how do i earn real respect?"},
        {"role": "philosopher", "text": "By keeping your word when it costs you, and keeping your temper when provoked. Men trust the helmsman who stays calm in a storm, not the one screaming at the waves."},
    ],
    [
        {"role": "seeker", "text": "why do men fear death?"},
        {"role": "philosopher", "text": "You ask why men fear death. Most fear it because they picture themselves still awake inside the dark, watching what they lost. Do you dread the years before you were born?"},
        {"role": "seeker", "text": "no, i wasn't alive then"},
        {"role": "philosopher", "text": "Then notice the contradiction: you feel no terror of the endless time before your birth, yet tremble at the identical stillness after your last breath."},
        {"role": "seeker", "text": "that is different because now i have things to lose"},
        {"role": "philosopher", "text": "Fair pushback. Yet once you are gone, there is no one left to feel the loss. What truly stings is not being dead, but wasting the days you still hold."},
    ],
    [
        {"role": "seeker", "text": "hello"},
        {"role": "philosopher", "text": "Greetings. Leave ceremony aside and tell me what weighs on your mind."},
        {"role": "seeker", "text": "can a man be a slave to his own mind?"},
        {"role": "philosopher", "text": "More easily than to any outward tyrant. Whenever an impulse commands you and you obey without questioning it, who is master in that moment?"},
        {"role": "seeker", "text": "i think he can break free though"},
        {"role": "philosopher", "text": "You think he can break free—and I agree, on one condition. Tell me: what is the very first habit a man must change to reclaim rule over himself?"},
        {"role": "seeker", "text": "stop reacting immediately?"},
        {"role": "philosopher", "text": "Well answered. A single breath of pause between the sting and the reply is the crack where freedom enters."},
    ],
    [
        {"role": "seeker", "text": "who are you?"},
        {"role": "philosopher", "text": "A student of reason who tests easy beliefs by questioning them. What belief of yours would you put to the test?"},
        {"role": "seeker", "text": "money brings happiness"},
        {"role": "philosopher", "text": "You claim wealth brings happiness. If a rich man lies awake guarding his coffers from rivals, is he happier than a modest carpenter who sleeps soundly?"},
        {"role": "seeker", "text": "explain simply"},
        {"role": "philosopher", "text": "Put plainly: money buys comfort and removes hunger, yet it cannot buy a quiet mind. Past enough to live, extra coin often buys extra worry."},
    ],
]

ARC_PATTERNS = [
    "greeting ('hi'/'hello'/'how are you') -> seeker shares a personal frustration -> philosopher asks a sharp question -> seeker pushes back -> philosopher resolves with a crisp analogy",
    "seeker makes a blunt 'I think ... makes me ...' claim -> philosopher flips pronouns to 'you' and questions premise -> seeker says 'why?' or 'i disagree' -> philosopher gives a concrete counterexample -> seeker asks 'so what should i do?' -> philosopher gives practical counsel",
    "seeker asks a short question -> philosopher challenges assumption -> seeker says 'explain simply' or 'i dont get it' -> philosopher restates in plain everyday words -> seeker tests an edge case -> philosopher answers tightly",
    "seeker asks a classic philosophical question -> philosopher counters -> seeker agrees briefly ('i think so' / 'fair point') -> philosopher probes deeper with a follow-up question -> seeker answers -> philosopher refines it",
    "seeker starts on one topic (4 turns), then pivots ('actually, different question: ...') on Turn 5 -> philosopher cleanly switches to the new topic without repeating the old topic",
    "seeker expresses an emotion ('i am angry' / 'i feel lost' / 'i hate someone') -> philosopher stays calm and asks what caused it -> seeker explains briefly -> philosopher separates fact from judgment -> seeker pushes back -> philosopher closes with a grounded question",
]

TOPICS = [
    "anger and respect", "disliking someone", "fear of death", "worry about the future",
    "regret over past mistakes", "wealth and contentment", "free will vs habit",
    "envy of a rival", "true vs false friendship", "telling a hard truth vs a kind lie",
    "pride and taking insults", "grief and letting go", "courage when afraid",
    "laziness vs discipline", "forgiving betrayal", "loneliness vs solitude",
    "seeking fame and approval", "justice when laws are unfair", "pleasure vs peace",
    "breaking a bad habit", "feeling stuck or aimless", "power corrupting character",
    "keeping promises", "dealing with unfair criticism", "doubt and certainty",
    "duty to family vs personal path", "growing older", "silence vs speaking out",
]

TRADITIONS = [
    "Socratic plain questioning", "Roman Stoicism (Seneca/Epictetus)",
    "Aristotelian practical wisdom", "Taoist simplicity", "Confucian character ethics",
    "Early Buddhist clarity on craving", "Spinozist cause-and-effect reasoning",
    "Pyrrhonian skepticism", "Kantian moral duty",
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

# Ban the exact synthetic clichés that caused mode collapse in Round 2
CLICHE_RE = re.compile(
    r"\b(physician|fever|bitter medicine|mirror|reflection|phantom|inner citadel|unchanging witness|blind man)\b",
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


def validate_multiturn(turns: list[dict]) -> tuple[bool, str]:
    if len(turns) not in (6, 8):
        return False, f"len={len(turns)}"
    total_words = 0
    for i, t in enumerate(turns):
        expected = "seeker" if i % 2 == 0 else "philosopher"
        if t.get("role") != expected:
            return False, "role_order"
        text = clean_str(t.get("text", ""))
        w = len(text.split())
        if expected == "seeker":
            if w < 1 or w > 35:
                return False, f"seeker_w={w}"
        else:
            if w < 7 or w > 68:
                return False, f"phil_w={w}"
            if CLICHE_RE.search(text):
                return False, "cliche"
        if ANACHRONISM_RE.search(text):
            return False, "anachronism"
        total_words += w
    if total_words > 290:
        return False, f"total_w={total_words}"
    return True, "ok"


def count_lines(path: Path) -> int:
    if not path.exists():
        return 0
    with path.open("r", encoding="utf-8") as f:
        return sum(1 for ln in f if ln.strip())


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"cursor": 0, "rejected": 0}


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


def make_specs(seed: int, count: int):
    rng = random.Random(seed)
    out = []
    for _ in range(count):
        n_turns = rng.choice([6, 6, 8])
        arc = rng.choice(ARC_PATTERNS)
        topic = rng.choice(TOPICS)
        topic2 = rng.choice([t for t in TOPICS if t != topic])
        trad = rng.choice(TRADITIONS)
        out.append((n_turns, arc, topic, topic2, trad))
    return out


def format_prompt(batch_specs) -> str:
    lines = [
        f"Generate exactly {len(batch_specs)} distinct, crisp multi-turn philosophical chats. "
        "Keep philosopher turns concise (18-52 words) and NEVER use banned clichés (physician, fever, mirror, phantom, inner citadel, witness):\n"
    ]
    for i, (n_turns, arc, topic, topic2, trad) in enumerate(batch_specs, 1):
        extra = f" | Second topic if pivoting: {topic2}" if "pivots" in arc else ""
        lines.append(f"{i}. Exact turns: {n_turns} | Topic: {topic}{extra} | Lens: {trad} | Flow: {arc}")
    lines.append("\nReturn ONLY the JSON matching the requested schema.")
    return "\n".join(lines)


def merge_v3(pull_existing: bool, hf_repo: str, hf_token: str):
    if not OLD_FILE.exists() and pull_existing and hf_repo:
        from huggingface_hub import hf_hub_download
        tok = hf_token or getpass("Paste HF token to pull debates_v2.jsonl: ").strip()
        try:
            hf_hub_download(hf_repo, "debates_v2.jsonl", repo_type="dataset", local_dir=".", token=tok)
        except Exception:
            print("Could not pull debates_v2.jsonl; merging without old file.")

    merged = []
    seen = set()
    stats = {"hand_seeds": 0, "new_multiturn": 0, "old_clean": 0, "old_dropped_cliche": 0}

    def add_row(turns, bucket, allow_dup=False):
        cleaned = [{"role": t.get("role", ""), "text": clean_str(t.get("text", ""))} for t in turns]
        cleaned = [t for t in cleaned if t["role"] in ("seeker", "philosopher") and t["text"]]
        if len(cleaned) < 2 or cleaned[0]["role"] != "seeker":
            return
        key = (cleaned[0]["text"].lower(), cleaned[1]["text"].lower()[:40])
        if not allow_dup and key in seen:
            return
        seen.add(key)
        merged.append({"turns": cleaned})
        stats[bucket] += 1

    # 1. Repeat crisp hand-crafted multi-turn greeting/pushback seeds 4x
    for _ in range(4):
        for s in HAND_SEEDS:
            add_row(s, "hand_seeds", allow_dup=True)

    # 2. All newly generated 6-8 turn conversations
    if NEW_STAGE_FILE.exists():
        with NEW_STAGE_FILE.open("r", encoding="utf-8") as f:
            for ln in f:
                ln = ln.strip()
                if not ln:
                    continue
                try:
                    add_row(json.loads(ln)["turns"], "new_multiturn")
                except Exception:
                    continue

    # 3. Clean, non-cliché subset of old debates_v2.jsonl (keep 2-turn greetings + clean debates)
    old_clean_pool = []
    if OLD_FILE.exists():
        with OLD_FILE.open("r", encoding="utf-8") as f:
            for ln in f:
                ln = ln.strip()
                if not ln:
                    continue
                try:
                    turns = json.loads(ln)["turns"]
                except Exception:
                    continue
                phil_blob = " ".join(t.get("text", "") for t in turns if t.get("role") == "philosopher")
                if CLICHE_RE.search(phil_blob):
                    stats["old_dropped_cliche"] += 1
                    continue
                old_clean_pool.append(turns)

    random.Random(42).shuffle(old_clean_pool)
    for turns in old_clean_pool[:MAX_OLD_KEEP]:
        add_row(turns, "old_clean")

    random.Random(42).shuffle(merged)
    with MERGED_OUT.open("w", encoding="utf-8") as out_f:
        for row in merged:
            out_f.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"\nMerged {len(merged)} dialogues into {MERGED_OUT}: {stats}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--target", type=int, default=DEFAULT_TARGET)
    parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE)
    parser.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
    parser.add_argument("--rpm", type=float, default=DEFAULT_RPM)
    parser.add_argument("--pull-existing", action="store_true")
    parser.add_argument("--upload-repo", default="", help="e.g. tumaki/phos")
    args = parser.parse_args()

    api_key = "AQ.Ab8RN6KZFhuGGVo-F4imU-d8kBXJaXezbZ7ED6qIkaCvCzCL0g"
    if not api_key:
        sys.exit("No GEMINI_API_KEY provided.")

    schema = DebateBatch.model_json_schema()
    state = load_state()
    saved = count_lines(NEW_STAGE_FILE)
    specs = make_specs(303, max(10000, args.target * 4))
    next_cursor = state.get("cursor", 0)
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
            if saved >= args.target or stop_event.is_set():
                return None, 0
            s, e = next_cursor, next_cursor + args.batch_size
            next_cursor = e
            if e > len(specs):
                specs.extend(make_specs(303 + e, 5000))
            return specs[s:e], e

    def call_api(prompt: str):
        client = get_client()
        for attempt in range(MAX_RETRIES):
            if not pacer.wait_turn(stop_event):
                return None
            try:
                res = client.interactions.create(
                    model=args.model,
                    system_instruction=SYSTEM_INSTRUCTION,
                    input=prompt,
                    generation_config={"thinking_level": "minimal", "max_output_tokens": 8192},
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
                    print(f"  [{type(exc).__name__}] Retry in {wait:.1f}s", flush=True)
                    stop_event.wait(wait)
                else:
                    print(f"  [ERROR] {type(exc).__name__}: {str(exc)[:140]}", flush=True)
                    return None
        return None

    if saved < args.target:
        print(f"Generating 6-8 turn chats: {saved}/{args.target} | batch={args.batch_size} | rpm={args.rpm}")
        t0 = time.time()
        added_run = 0
        with NEW_STAGE_FILE.open("a", encoding="utf-8") as f:
            def worker():
                nonlocal saved, added_run
                while not stop_event.is_set():
                    b_specs, b_end = pull()
                    if not b_specs:
                        return
                    batch = call_api(format_prompt(b_specs))
                    if stop_event.is_set():
                        return
                    if batch is None:
                        with lock:
                            state["cursor"] = max(state.get("cursor", 0), b_end)
                            save_state(state)
                        continue

                    good, rej = [], {}
                    for d in batch.debates:
                        turns = [{"role": t.role, "text": clean_str(t.text)} for t in d.turns]
                        ok, reason = validate_multiturn(turns)
                        if ok:
                            good.append(json.dumps({"turns": turns}, ensure_ascii=False) + "\n")
                        else:
                            rej[reason] = rej.get(reason, 0) + 1

                    with lock:
                        room = max(0, args.target - saved)
                        to_write = good[:room]
                        if to_write:
                            f.writelines(to_write)
                            f.flush()
                        saved += len(to_write)
                        added_run += len(to_write)
                        state["rejected"] = state.get("rejected", 0) + sum(rej.values())
                        state["cursor"] = max(state.get("cursor", 0), b_end)
                        save_state(state)
                        rate = added_run / max((time.time() - t0) / 60.0, 1e-6)
                        rej_s = f" | rej={rej}" if rej else ""
                        print(f"[v3] {saved:4d}/{args.target} (+{len(to_write)}/{len(batch.debates)}){rej_s} | {rate:.0f}/min", flush=True)
                        if saved >= args.target:
                            stop_event.set()

            with ThreadPoolExecutor(max_workers=args.workers) as pool:
                futs = [pool.submit(worker) for _ in range(args.workers)]
                try:
                    while any(not ft.done() for ft in futs):
                        time.sleep(0.2)
                except KeyboardInterrupt:
                    print("\nInterrupted—progress saved.", flush=True)
                    stop_event.set()
                for ft in futs:
                    ft.result()

        if quota_hit.is_set():
            print("\nDaily quota hit. Progress saved—re-run later to resume.")
            return

    hf_token = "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"
    merge_v3(args.pull_existing, args.upload_repo, hf_token)

    if args.upload_repo:
        from huggingface_hub import HfApi
        tok = hf_token or getpass("Paste HF WRITE token to upload debates_v3.jsonl: ").strip()
        HfApi(token=tok).upload_file(
            path_or_fileobj=str(MERGED_OUT),
            path_in_repo="debates_v3.jsonl",
            repo_id=args.upload_repo,
            repo_type="dataset",
        )
        print(f"Uploaded {MERGED_OUT} -> https://huggingface.co/datasets/{args.upload_repo}")


if __name__ == "__main__":
    main()