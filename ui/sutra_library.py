"""Domain classification and metadata search for the Sutra Library."""

from collections.abc import Iterator, Mapping
from unicodedata import combining, normalize

from models import Sutra


SUTRA_DOMAIN_IDS = {
    "Arithmetic Sutras": (
        "S05",
        "S02",
        "S03",
        "S04",
        "S12",
        "S14",
        "S15",
    ),
    "Algebraic Sutras": (
        "S06",
        "S07",
        "S08",
        "S09",
        "S10",
        "S11",
        "S13",
        "S16",
        "S17",
    ),
}

TRADITIONAL_NAMES = {
    "S05": "Ekādhikena Pūrveṇa",
    "S02": "Nikhilam Navatashcaramam Dashatah",
    "S03": "Ūrdhva-Tiryagbhyām",
    "S04": "Parāvartya Yojayet",
    "S12": "Śeṣānyankena Caramena",
    "S14": "Ekanyūnena Pūrveṇa",
    "S15": "Yāvadūnam",
    "S06": "Śūnyam Sāmyasamuccaye",
    "S07": "Ānurūpye Śūnyamanyat",
    "S08": "Saṅkalana-Vyavakalanābhyām",
    "S09": "Pūrṇāpūrṇābhyām",
    "S10": "Calana-Kalanābhyām",
    "S11": "Vyaṣṭi-Samaṣṭi",
    "S13": "Sopāntyadvayamantyam",
    "S16": "Guṇitasamuccayaḥ",
    "S17": "Guṇakasamuccayaḥ",
}


def _metadata_strings(value: object) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, Mapping):
        for key, item in value.items():
            yield str(key)
            yield from _metadata_strings(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _metadata_strings(item)


def _normalize_search_text(value: str) -> str:
    decomposed = normalize("NFKD", value.casefold())
    return "".join(character for character in decomposed if not combining(character))


def sutra_matches_query(
    sutra: Sutra, query: str, traditional_name: str = ""
) -> bool:
    """Search source metadata, application details, and the traditional display name."""
    normalized_query = _normalize_search_text(query.strip())
    if not normalized_query:
        return True

    fields = (
        sutra.sutra_id,
        sutra.name,
        sutra.sanskrit,
        sutra.transliteration,
        sutra.translation,
        traditional_name,
        *_metadata_strings(sutra.mathematical_interpretation),
        *_metadata_strings(sutra.operations),
        *_metadata_strings(sutra.applicability),
        *_metadata_strings(sutra.additional_data),
    )
    metadata = _normalize_search_text(" ".join(fields))
    return normalized_query in metadata
