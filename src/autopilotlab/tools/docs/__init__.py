"""Adapters de documentos multi-formato."""

from .base import (
    DocumentAdapter,
    DocumentAdapterError,
    DocumentReadResult,
    ReadOnlyDocumentError,
    UnsupportedFormatError,
    extract_targets_from_value,
)
from .registry import DocumentRegistry, default_registry

__all__ = [
    "DocumentAdapter",
    "DocumentAdapterError",
    "DocumentReadResult",
    "ReadOnlyDocumentError",
    "UnsupportedFormatError",
    "DocumentRegistry",
    "default_registry",
    "extract_targets_from_value",
]
