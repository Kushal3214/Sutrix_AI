"""Load and retrieve structured sutra knowledge."""

import json
from pathlib import Path
from typing import Any, Mapping

from models import Sutra


DEFAULT_SUTRAS_PATH = Path(__file__).parent / "sutras" / "nikhilam.json"
REQUIRED_FIELDS = {
    "sutra_id",
    "name",
    "sanskrit",
    "transliteration",
    "translation",
    "linguistic_interpretation",
    "mathematical_interpretation",
    "operation",
    "applicability",
    "multiplication_cases",
    "worked_examples",
    "limitations",
    "source",
}


class KnowledgeError(Exception):
    """Base error for knowledge loading and retrieval failures."""


class KnowledgeFileError(KnowledgeError):
    """Raised when a knowledge file cannot be read or parsed."""


class KnowledgeValidationError(KnowledgeError):
    """Raised when a knowledge record has an invalid structure."""


class SutraNotFoundError(KnowledgeError):
    """Raised when no sutra matches a requested ID or name."""


class KnowledgeBase:
    """In-memory index of sutras loaded from a JSON knowledge document."""

    def __init__(self, sutras: tuple[Sutra, ...]) -> None:
        self._sutras = sutras
        self._by_id = {sutra.sutra_id.casefold(): sutra for sutra in sutras}
        self._by_name = {sutra.name.casefold(): sutra for sutra in sutras}

    @classmethod
    def load(cls, path: str | Path = DEFAULT_SUTRAS_PATH) -> "KnowledgeBase":
        """Load sutras from a JSON file."""
        file_path = Path(path)
        file_paths = (
            tuple(sorted(file_path.parent.glob("*.json")))
            if file_path == DEFAULT_SUTRAS_PATH
            else (file_path,)
        )
        payloads = [cls._load_payload(current_path) for current_path in file_paths]
        records = [
            record
            for payload, current_path in zip(payloads, file_paths)
            for record in cls._records_from_payload(payload, current_path)
        ]
        if not records:
            raise KnowledgeValidationError("Knowledge document contains no sutras")
        sutras = tuple(
            cls._sutra_from_record(record, index)
            for index, record in enumerate(records)
        )
        return cls(sutras)

    @staticmethod
    def _load_payload(file_path: Path) -> Any:
        try:
            with file_path.open(encoding="utf-8") as file:
                return json.load(file)
        except FileNotFoundError as error:
            raise KnowledgeFileError(
                f"Knowledge file was not found: {file_path}"
            ) from error
        except OSError as error:
            raise KnowledgeFileError(
                f"Knowledge file could not be read: {file_path}: {error}"
            ) from error
        except json.JSONDecodeError as error:
            raise KnowledgeFileError(
                f"Knowledge file contains invalid JSON at line {error.lineno}, "
                f"column {error.colno}: {file_path}"
            ) from error

    @staticmethod
    def _records_from_payload(payload: Any, file_path: Path) -> list[Mapping[str, Any]]:
        if isinstance(payload, list):
            records = payload
        elif isinstance(payload, dict) and isinstance(payload.get("sutras"), list):
            records = payload["sutras"]
        elif isinstance(payload, dict):
            records = [payload]
        else:
            raise KnowledgeValidationError(
                f"Knowledge document must be an object, sutra list, or object with "
                f"a 'sutras' list: {file_path}"
            )

        if not records:
            raise KnowledgeValidationError(
                f"Knowledge document contains no sutras: {file_path}"
            )
        return records

    @staticmethod
    def _sutra_from_record(record: Any, index: int) -> Sutra:
        if not isinstance(record, dict):
            raise KnowledgeValidationError(
                f"Sutra record {index} must be a JSON object"
            )
        missing = sorted(REQUIRED_FIELDS - record.keys())
        if missing:
            raise KnowledgeValidationError(
                f"Sutra record {index} is missing required fields: {', '.join(missing)}"
            )
        try:
            return Sutra.from_dict(record)
        except (KeyError, TypeError) as error:
            raise KnowledgeValidationError(
                f"Sutra record {index} has invalid field types: {error}"
            ) from error

    def get_sutra(self, identifier: str) -> Sutra:
        """Retrieve a sutra by ID or exact name, ignoring case and surrounding space."""
        if not isinstance(identifier, str) or not identifier.strip():
            raise SutraNotFoundError("Sutra ID or name must be a non-empty string")
        key = identifier.strip().casefold()
        sutra = self._by_id.get(key) or self._by_name.get(key)
        if sutra is None:
            raise SutraNotFoundError(f"No sutra found for ID or name: {identifier}")
        return sutra

    @property
    def sutras(self) -> tuple[Sutra, ...]:
        """Return all loaded sutras in source order."""
        return self._sutras