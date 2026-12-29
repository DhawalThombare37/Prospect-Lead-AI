"""Auto-discovers all provider modules in app/providers/ on package import."""

import importlib
import pkgutil

from app.providers.base import (
    LeadSourceProvider,
    ProviderConfigurationError,
    ProviderRateLimitError,
    RawLead,
)
from app.providers.registry import get_provider, list_providers, register_provider

# Automatically import every module in app.providers so @register_provider runs
# without requiring edits anywhere outside the providers/ package.
for _module_info in pkgutil.iter_modules(__path__):
    if _module_info.name not in {"base", "registry"}:
        importlib.import_module(f"{__name__}.{_module_info.name}")

__all__ = [
    "LeadSourceProvider",
    "RawLead",
    "ProviderRateLimitError",
    "ProviderConfigurationError",
    "register_provider",
    "get_provider",
    "list_providers",
]
