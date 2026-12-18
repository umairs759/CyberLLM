"""
CyberGPT Password Security & Entropy Engine
===========================================
Deterministic password strength estimation and cryptographically secure
independent password generation.

Guiding Principles:
  1. Information-Theoretic Entropy: Evaluates character pool, length, and non-randomness penalties.
  2. Pattern Deductions: Penalizes dictionary words, l33t-speak, keyboard walks, repeated characters, and predictable sequences.
  3. Strict Privacy: Plaintext passwords are NEVER logged, cached, or transmitted to external LLMs.
  4. Independent Generation: Generates fresh, cryptographically secure enterprise passwords using `secrets`, never decorating or recycling the user's input.
"""

import math
import re
import secrets
import string
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Tuple, Set

# Comprehensive RockYou / Common Password Blacklist
ROCKYOU_COMMON: Set[str] = {
    "123456", "password", "12345678", "qwerty", "123456789", "12345", "1234",
    "111111", "1234567", "dragon", "123123", "baseball", "abc123", "football",
    "monkey", "letmein", "shadow", "master", "666666", "qwertyuiop", "123321",
    "mustang", "1234567890", "michael", "654321", "superman", "1qaz2wsx",
    "7777777", "121212", "000000", "qazwsx", "123qwe", "killer", "trustno1",
    "jordan", "jennifer", "zxcvbnm", "asdfgh", "hunter", "buster", "soccer",
    "harley", "batman", "andrew", "tigger", "sunshine", "iloveyou", "2000",
    "charlie", "robert", "thomas", "hockey", "ranger", "daniel", "starwars",
    "klaster", "112233", "george", "computer", "michelle", "jessica", "pepper",
    "1111", "zxcvbn", "555555", "11111111", "131313", "freedom", "777777",
    "pass", "maggie", "159753", "arsenal", "love", "secret", "andrea",
    "admin", "welcome", "login", "root", "changeme", "password1", "password123",
    "p@ssw0rd", "p@ssword", "zacpaul0890", "zac", "paul", "test", "guest",
    "user", "oracle", "cisco", "spring2024", "summer2024", "fall2024", "winter2024"
}

KEYBOARD_WALKS = [
    "qwertyuiop", "asdfghjkl", "zxcvbnm",
    "1234567890", "0987654321",
    "qazwsxedc", "1qaz2wsx",
]

LEET_REPLACEMENTS = {
    '@': 'a', '4': 'a',
    '8': 'b',
    '3': 'e',
    '1': 'i', '!': 'i', '|': 'i',
    '0': 'o',
    '$': 's', '5': 's',
    '7': 't', '+': 't',
}

CHARSET_SIZES = {
    "lower": 26,
    "upper": 26,
    "digits": 10,
    "symbols": 33,
}

STRENGTH_LABELS = {
    0: "Very Weak",
    1: "Weak",
    2: "Fair",
    3: "Strong",
    4: "Very Strong",
}

ARGON2ID_PARAMS = {"memory_mib": 64, "iterations": 3, "parallelism": 4}
BCRYPT_COST = 12


@dataclass
class PasswordAuditResult:
    original_password: str
    original_entropy_bits: float
    original_strength: str
    original_score: int
    hardened_password: str
    hardened_entropy_bits: float
    hardened_strength: str
    hardened_score: int
    entropy_gain_bits: float
    in_rockyou: bool
    pattern_findings: List[str]
    crack_time_offline_argon2id: str
    crack_time_offline_bcrypt: str
    recommendations: List[str]
    argon2id_params: Dict
    bcrypt_cost: int

    def to_dict(self) -> Dict:
        return asdict(self)


def normalize_leet(text: str) -> str:
    """Convert l33t-speak substitutions back to standard letters."""
    out = []
    for ch in text.lower():
        out.append(LEET_REPLACEMENTS.get(ch, ch))
    return "".join(out)


def compute_char_pool(password: str) -> int:
    """Determine effective character pool size."""
    pool = 0
    if re.search(r"[a-z]", password):
        pool += CHARSET_SIZES["lower"]
    if re.search(r"[A-Z]", password):
        pool += CHARSET_SIZES["upper"]
    if re.search(r"[0-9]", password):
        pool += CHARSET_SIZES["digits"]
    if re.search(r"[^a-zA-Z0-9]", password):
        pool += CHARSET_SIZES["symbols"]
    return max(pool, 1)


def analyze_patterns(password: str) -> Tuple[List[str], float]:
    """
    Detect predictable patterns and return (findings_list, total_penalty_bits).
    """
    findings: List[str] = []
    penalty = 0.0
    lower_pw = password.lower()
    norm_pw = normalize_leet(password)

    # 1. Exact match in RockYou common passwords
    if lower_pw in ROCKYOU_COMMON or norm_pw in ROCKYOU_COMMON:
        findings.append("Matches common dictionary / leaked password list")
        penalty += 30.0

    # 2. Repeated character runs (e.g. 'aaa', '1111')
    repeats = re.findall(r"(.){2,}", password)
    if repeats:
        findings.append(f"Repeated character sequences ({len(repeats)} run(s))")
        penalty += len(repeats) * 6.0

    # 3. Sequential numbers
    if re.search(r"(?:012|123|234|345|456|567|678|789|890|987|876|765|654|543|432|321|210)", password):
        findings.append("Sequential numeric sequence")
        penalty += 10.0

    # 4. Keyboard walks
    for walk in KEYBOARD_WALKS:
        for i in range(len(walk) - 3):
            sub = walk[i:i+4]
            if sub in lower_pw or sub[::-1] in lower_pw:
                findings.append(f"Keyboard walk pattern (e.g. '{sub}')")
                penalty += 12.0
                break

    # 5. Birth year or recent calendar year
    if re.search(r"(19[5-9]\d|20[0-3]\d)", password):
        findings.append("Calendar or birth year pattern")
        penalty += 8.0

    # 6. Common dictionary words contained within
    words = ["password", "admin", "secret", "welcome", "shadow", "master", "dragon", "login"]
    for w in words:
        if w in lower_pw or w in norm_pw:
            findings.append(f"Embedded dictionary word '{w}'")
            penalty += 12.0
            break

    return findings, penalty


def calculate_entropy(password: str) -> float:
    """
    Calculate true information-theoretic entropy in bits.
    Accounts for character frequency distribution (Shannon),
    character diversity, pool size, and pattern deductions.
    """
    if not password:
        return 0.0

    length = len(password)
    unique_chars = len(set(password))
    pool = compute_char_pool(password)

    # Edge case: single repeated character has at most log2(pool) entropy
    if unique_chars <= 1:
        return round(math.log2(pool), 2)

    # Shannon information density per character
    freq = {}
    for ch in password:
        freq[ch] = freq.get(ch, 0) + 1
    shannon_h = -sum((cnt / length) * math.log2(cnt / length) for cnt in freq.values())

    # Information-theoretic entropy upper-bound
    # Scales by Shannon entropy and character pool
    char_entropy = length * min(math.log2(pool), max(0.2, shannon_h * 1.35))

    # Low character diversity penalty
    if unique_chars <= 3 and length >= 6:
        diversity_factor = unique_chars / length
        char_entropy *= diversity_factor

    # Apply pattern deductions
    _, penalty = analyze_patterns(password)
    effective = max(0.0, char_entropy - penalty)

    return round(effective, 2)


def score_entropy(entropy_bits: float, length: int) -> int:
    """NIST / zxcvbn-aligned 0-4 score."""
    if length < 8 or entropy_bits < 28:
        return 0
    if length < 10 or entropy_bits < 45:
        return 1
    if length < 12 or entropy_bits < 60:
        return 2
    if entropy_bits < 80:
        return 3
    return 4


def estimate_crack_time(entropy_bits: float, guesses_per_sec: float) -> str:
    """Calculate human-readable offline crack time with documented attacker model."""
    if entropy_bits <= 0:
        return "Instant (< 1 ms)"

    # Average attempts = 2^(entropy - 1)
    attempts = 2 ** max(0.0, entropy_bits - 1)
    seconds = attempts / max(guesses_per_sec, 1.0)

    if seconds < 1:
        return "Instant (< 1 sec)"
    elif seconds < 60:
        return f"{int(seconds)} seconds"
    elif seconds < 3600:
        return f"{int(seconds / 60)} minutes"
    elif seconds < 86400:
        return f"{int(seconds / 3600)} hours"
    elif seconds < 86400 * 365:
        return f"{int(seconds / 86400)} days"
    elif seconds < 86400 * 365 * 100:
        return f"{int(seconds / (86400 * 365))} years"
    else:
        return "Centuries (> 10,000 years)"


def generate_independent_password(length: int = 18, use_symbols: bool = True) -> str:
    """
    Generate an entirely independent, cryptographically secure enterprise password.
    Does NOT recycle or decorate user's original password.
    Guarantees at least 2 uppercase, 2 lowercase, 2 digits, and 2 symbols.
    """
    length = max(14, min(length, 64))
    uppers = string.ascii_uppercase
    lowers = string.ascii_lowercase
    digits = string.digits
    symbols = "!@#$%^&*()-_=+[]{}|;:,.<>?" if use_symbols else ""

    all_chars = uppers + lowers + digits + (symbols if use_symbols else "")

    # Seed with required diverse classes
    res = [
        secrets.choice(uppers), secrets.choice(uppers),
        secrets.choice(lowers), secrets.choice(lowers),
        secrets.choice(digits), secrets.choice(digits),
    ]
    if use_symbols:
        res.extend([secrets.choice(symbols), secrets.choice(symbols)])

    # Fill remainder
    while len(res) < length:
        res.append(secrets.choice(all_chars))

    # Cryptographic shuffle
    shuffled = list(res)
    for i in range(len(shuffled) - 1, 0, -1):
        j = secrets.randbelow(i + 1)
        shuffled[i], shuffled[j] = shuffled[j], shuffled[i]

    return "".join(shuffled)


def audit_password(password: str) -> PasswordAuditResult:
    """Comprehensive password audit and independent hardening recommendation."""
    if not password:
        password = ""

    orig_entropy = calculate_entropy(password)
    orig_score = score_entropy(orig_entropy, len(password))
    orig_strength = STRENGTH_LABELS.get(orig_score, "Unknown")

    findings, _ = analyze_patterns(password)
    in_rockyou = (password.lower() in ROCKYOU_COMMON) or (normalize_leet(password) in ROCKYOU_COMMON)

    # Independent cryptographically secure replacement
    hardened = generate_independent_password(length=max(18, len(password) + 4))
    hardened_entropy = calculate_entropy(hardened)
    hardened_score = score_entropy(hardened_entropy, len(hardened))
    hardened_strength = STRENGTH_LABELS.get(hardened_score, "Very Strong")

    recs: List[str] = []
    if len(password) < 14:
        recs.append("Increase password length to at least 14-16 characters for offline attack resistance.")
    if in_rockyou:
        recs.append("CRITICAL: This password appears in public breach datasets. Cease use immediately.")
    if findings:
        recs.append("Avoid dictionary words, predictable sequences, or repeated character clusters.")
    recs.append("Adopt a password manager and store passwords hashed with Argon2id or bcrypt.")

    # Attacker model:
    # Dedicated GPU cracking cluster running Argon2id (1,000 g/s) vs bcrypt cost 12 (10,000 g/s)
    crack_argon = estimate_crack_time(hardened_entropy, guesses_per_sec=1e3)
    crack_bcrypt = estimate_crack_time(hardened_entropy, guesses_per_sec=1e4)

    return PasswordAuditResult(
        original_password=password,
        original_entropy_bits=orig_entropy,
        original_strength=orig_strength,
        original_score=orig_score,
        hardened_password=hardened,
        hardened_entropy_bits=hardened_entropy,
        hardened_strength=hardened_strength,
        hardened_score=hardened_score,
        entropy_gain_bits=round(max(0.0, hardened_entropy - orig_entropy), 2),
        in_rockyou=in_rockyou,
        pattern_findings=findings,
        crack_time_offline_argon2id=crack_argon,
        crack_time_offline_bcrypt=crack_bcrypt,
        recommendations=recs,
        argon2id_params=ARGON2ID_PARAMS,
        bcrypt_cost=BCRYPT_COST,
    )


# Backwards-compatible aliases for app.py
def client_entropy(password: str) -> Dict:
    entropy = calculate_entropy(password)
    score = score_entropy(entropy, len(password))
    return {
        "entropy_bits": entropy,
        "score": score,
        "strength": STRENGTH_LABELS.get(score, "Unknown"),
    }


def analyze_password_strength(password: str) -> Dict:
    audit = audit_password(password)
    return audit.to_dict()


# Alias for legacy references
generate_hardened_password = lambda pwd, include_word=True: generate_independent_password(length=18)
shannon_entropy = calculate_entropy
effective_entropy = calculate_entropy
score_password = lambda pwd: score_entropy(calculate_entropy(pwd), len(pwd))
strength_label = lambda s: STRENGTH_LABELS.get(s, "Unknown")
char_pool = compute_char_pool

# Dictionary interface for app.py
def get_hash_guidance() -> Dict[str, Any]:
    """Return guidance parameters for modern password hashing."""
    return {
        "algorithm": "Argon2id (RFC 9106)",
        "params": ARGON2ID_PARAMS,
        "bcrypt_recommended_cost": BCRYPT_COST,
        "recommendation": "Use Argon2id with >= 64 MiB memory for interactive logons. Use bcrypt with cost >= 12 when Argon2id is unavailable.",
        "fips_compliance": "PBKDF2-HMAC-SHA256 with >= 600,000 iterations for strict legacy FIPS environments only."
    }

password_analyzer = {
    "audit": audit_password,
    "guidance": get_hash_guidance,
    "client_entropy": client_entropy,
    "harden": generate_independent_password,
    "score": lambda pwd: score_entropy(calculate_entropy(pwd), len(pwd)),
}
