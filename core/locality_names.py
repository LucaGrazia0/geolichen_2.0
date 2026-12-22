"""Shared conservative name variants; keep the original specimen text intact."""
import re
import unicodedata
from difflib import SequenceMatcher


def normalize_name(value):
    text = str(value or '').replace('’', "'").replace('`', "'")
    text = unicodedata.normalize('NFKD', text.casefold())
    text = ''.join(c for c in text if not unicodedata.combining(c))
    return re.sub(r'\s+', ' ', text.replace(',', ' ')).strip()


def name_variants(value):
    original = re.sub(r'\s+', ' ', str(value or '').strip()).replace('’', "'").replace('`', "'")
    expanded = original
    for pattern, word in ((r'\b(?:m\.te|mt\.)\s*', 'Monte '),
                          (r'\brif\.\s*', 'Rifugio '),
                          (r'\bp\.so\s*', 'Passo '),
                          (r'\bl\.to\s*', 'Laghetto ')):
        expanded = re.sub(pattern, word, expanded, flags=re.IGNORECASE)
    variants = [original, expanded]
    folded = unicodedata.normalize('NFKD', expanded)
    variants.append(''.join(c for c in folded if not unicodedata.combining(c)))
    return list(dict.fromkeys(v.strip() for v in variants if v.strip()))


def locality_kind(value):
    text = normalize_name(name_variants(value)[-1]) if str(value or '').strip() else ''
    for kind, pattern in (
        ('pass', r'\b(passo|forcella|sella|bocchetta)\b'),
        ('summit_peak', r'\b(cima|vetta|pizzo|punta|corno)\b'),
        ('mountain_area', r'\b(monte|montagna|colle|dosso|poggio)\b'),
        ('valley', r'\b(valle|val)\b'),
        ('hydro', r'\b(lago|laghetto|laghetti|torrente|rio|fiume)\b'),
        ('forest_area', r'\b(bosco|foresta|selva)\b'),
        ('refuge_malga', r'\b(rifugio|bivacco|malga|baita)\b'),
    ):
        if re.search(pattern, text):
            return kind
    return 'locality'


def distinctive_tokens(query, municipality=None):
    variants = name_variants(query)
    normalized = normalize_name(variants[-1]) if variants else ''
    stop = set(('monte montagna cima vetta pizzo punta corno colle dosso poggio passo forcella '
                'sella bocchetta valle val lago laghetto laghetti laghi rifugio bivacco malga baita '
                'bosco foresta selva di del della delle degli dei d dell al alla alle il la lo i le Italia').lower().split())
    # An address context is not the locality's own name: "Braone" alone
    # cannot match "Foppe di Braone" when Braone is the known municipality.
    town_tokens = set(re.findall(r"[\w]+", normalize_name(municipality))) - {'comune', 'di'}
    tokens = [t for t in re.findall(r"[\w]+", normalized)
              if len(t) > 2 and t not in stop and t not in town_tokens and not t.isdigit()]
    return tokens


def name_evidence(query, candidate_name, municipality=None):
    """Separate exact own-name agreement from partial token/typo evidence."""
    variants = name_variants(query)
    expected = normalize_name(variants[-1]) if variants else ''
    names = re.findall(r"[\w]+", normalize_name(candidate_name))
    tokens = distinctive_tokens(query, municipality)
    matches = [max((SequenceMatcher(None, token, name).ratio() for name in names), default=0)
               for token in tokens]
    coverage = sum(v >= .75 for v in matches) / len(matches) if matches else 0.0
    exact = sum(v == 1 for v in matches) / len(matches) if matches else 0.0
    tier = (3 if expected and expected == normalize_name(candidate_name) else
            2 if matches and exact == 1 else 1 if matches and coverage == 1 else 0)
    return tier, coverage


def plausible_name(query, candidate_name, municipality=None):
    """Discard unrelated fuzzy hits, retaining distinctive names and typos."""
    tokens = distinctive_tokens(query, municipality)
    if not tokens:
        return True
    return name_evidence(query, candidate_name, municipality)[1] > 0


def strip_locality_noise(value):
    """Remove universal non-toponymic noise (elevations, aspects, admin abbreviations)."""
    text = str(value or '').strip()
    if not text:
        return ''
    # Elevations and numeric measurements (e.g., "ca. 2100 m", "1750 m s.l.m.", "alt. 1800")
    text = re.sub(
        r'\b(?:ca\.?|circa|alt\.?|elev\.?)?\s*\d+(?:[.,–-]\d+)?\s*(?:m(?:\s*s\.?l\.?m\.?)?|mt\.?|ft)\b',
        ' ', text, flags=re.I,
    )
    text = re.sub(r'\b(?:alt\.?|elev\.?)\s*\d+(?:[.,–-]\d+)?\b', ' ', text, flags=re.I)
    # Aspects / exposures and standalone cardinal directions
    text = re.sub(
        r'\b(?:slopes?|exp\.?|esposizione)\s+(?:[NSEWO]{1,3}|nord|sud|est|ovest)\b',
        ' ', text, flags=re.I,
    )
    text = re.sub(r'\(\s*(?:\+/-|±)\s*\d+(?:[.,]\d+)?\s*\)', ' ', text)
    text = re.sub(r'(?<!°)\b(?:N|S|E|W|O|NE|NW|NO|SE|SW|SO|NNE|NNW|SSE|SSW|ENE|ESE|WNW|WSW)\b', ' ', text)
    # Dotted administrative/descriptive abbreviations
    text = re.sub(r'\b(?:Prov|Com|Reg|Distr|Krs|Dep|ca|alt|exp)\.', ' ', text, flags=re.I)
    text = re.sub(r'(?:^|\s)~(?:\s|$)', ' ', text)
    text = re.sub(r'[,;:\s]+/\s*', ' / ', text)
    text = re.sub(r'\s*/[,;:\s]+', ' / ', text)
    text = re.sub(r'\s+', ' ', text).strip(' .,;:-')
    return text


_GEO_SUFFIXES = (
    'see', 'berg', 'joch', 'tal', 'alm', 'spitze', 'kogel', 'bach', 'pass',
    'lago', 'monte', 'val', 'passo',
)
_SPATIAL_PREPS = {
    'zum', 'zur', 'ober', 'unter', 'bei', 'am', 'sopra', 'sotto', 'presso', 'near',
}


def _extract_unseparated_candidates(text):
    """Extract up to 3 short toponym candidates from unseparated descriptive prose."""
    cleaned = strip_locality_noise(text)
    if not cleaned:
        return []
    tokens = [re.sub(r'^[^\w]+|[^\w]+$', '', t) for t in cleaned.split()]
    tokens = [t for t in tokens if t]
    if not tokens:
        return []

    # Map normalized candidate -> (has_geo_suffix, position, is_capitalized, text)
    scored = {}

    def _add(cand, pos, geo_suffix=False):
        if not cand or len(cand) < 4:
            return
        key = normalize_name(cand)
        if not key:
            return
        is_cap = 1 if cand[0].isupper() else 0
        score = (1 if geo_suffix else 0, pos, is_cap)
        prev = scored.get(key)
        if prev is None or score > prev[:3]:
            scored[key] = (*score, cand)

    for i, tok in enumerate(tokens):
        low = tok.lower()
        if low in ('lago', 'monte', 'val', 'passo') and i + 1 < len(tokens) and tokens[i + 1][0].isupper():
            _add(f'{tok} {tokens[i + 1]}', i + 1, geo_suffix=True)
        elif len(tok) >= 4 and low.endswith(_GEO_SUFFIXES):
            _add(tok, i, geo_suffix=True)
        if low in _SPATIAL_PREPS and i + 1 < len(tokens):
            nxt = tokens[i + 1]
            if len(nxt) >= 4 and nxt[0].isupper():
                _add(nxt, i + 1, geo_suffix=nxt.lower().endswith(_GEO_SUFFIXES))

    if not scored:
        cap_tokens = [(i, tok) for i, tok in enumerate(tokens) if len(tok) >= 4 and tok[0].isupper()]
        for i, tok in cap_tokens[-2:]:
            _add(tok, i, geo_suffix=False)

    ranked = sorted(scored.values(), key=lambda item: item[:3], reverse=True)
    return [item[3] for item in ranked[:3]]


def search_variants(value, municipality=None):
    """Search-only simplifications; never rewrite the semantic record or aliases."""
    variants = name_variants(value)
    if not variants:
        return []
    expanded = variants[-1]
    # Joining words are useful in descriptions but may dilute a name search.
    compact = re.sub(r"\b(di|del|della|delle|degli|dei|dell)\b[' ]*", ' ', expanded, flags=re.I)
    compact = re.sub(r'\s+', ' ', compact).strip()
    town = normalize_name(municipality)
    town = re.sub(r'^comune\s+di\s+', '', town)
    core = expanded
    if town:
        normalized = normalize_name(expanded)
        # Remove only a complete municipality suffix, not homonymous substrings
        # inside the toponym. All candidates are still checked on the full name.
        match = re.search(r'(?:\s+(?:di|del|della))?\s+' + re.escape(town) + r'$', normalized)
        if match and normalized[:match.start()].strip():
            core = normalized[:match.start()].strip()
    plan = [*variants, compact, core]
    if municipality and core != expanded:
        plan.append(f'{core}, {municipality}')
    elif municipality:
        plan.append(f'{expanded}, {municipality}')
    plan.append(f'{expanded}, Italia')
    # Extract parenthetical aliases and segments separated by /, ,, ;
    for paren in re.findall(r'\(([^()]+)\)', str(value or '')):
        cleaned_paren = strip_locality_noise(paren)
        if cleaned_paren and any(c.isalnum() for c in cleaned_paren):
            plan.append(cleaned_paren)
    without_parens = re.sub(r'\([^()]*\)', ' ', str(value or ''))
    for part in re.split(r'(?<!\bc)/(?!o\b)|[,;]+', without_parens, flags=re.I):
        cleaned_part = strip_locality_noise(part)
        if cleaned_part and any(c.isalnum() for c in cleaned_part):
            plan.append(cleaned_part)
    raw_text = str(value or '')
    if not re.search(r'[/,;()]', raw_text) and len(raw_text.split()) >= 5:
        plan.extend(_extract_unseparated_candidates(raw_text))
    seen = set()
    result = []
    for query in plan:
        key = normalize_name(query)
        if key and key not in seen:
            seen.add(key)
            result.append(query)
    return result
