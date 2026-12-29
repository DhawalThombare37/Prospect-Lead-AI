"""Dynamic provider registry so new providers require zero changes outside providers/."""

from typing import Dict, List, Optional, Type

from app.providers.base import LeadSourceProvider, ProviderConfigurationError
from app.schemas.settings import ProviderInfoOut

_REGISTRY: Dict[str, Type[LeadSourceProvider]] = {}


def register_provider(cls: Type[LeadSourceProvider]) -> Type[LeadSourceProvider]:
    """Class decorator that registers a LeadSourceProvider implementation."""
    _REGISTRY[cls.name] = cls
    return cls


def get_provider(name: str, api_key: Optional[str] = None) -> LeadSourceProvider:
    """Instantiate a registered provider by name."""
    key = name.strip().lower()
    if key not in _REGISTRY:
        available = ", ".join(sorted(_REGISTRY.keys()))
        raise ValueError(f"Unknown lead provider '{name}'. Available: {available}")
    provider_cls = _REGISTRY[key]
    instance = provider_cls(api_key=api_key)
    if provider_cls.requires_api_key and not instance.is_configured():
        raise ProviderConfigurationError(
            f"Provider '{provider_cls.display_name}' requires an API key. "
            f"Configure it in Settings or switch to a free provider (mock, github, csv)."
        )
    return instance


def list_providers(configured_keys: Optional[Dict[str, str]] = None) -> List[ProviderInfoOut]:
    """List metadata for all registered providers."""
    keys = configured_keys or {}
    items: List[ProviderInfoOut] = []
    for name in sorted(_REGISTRY.keys()):
        cls = _REGISTRY[name]
        instance = cls(api_key=keys.get(name))
        items.append(
            ProviderInfoOut(
                name=cls.name,
                display_name=cls.display_name,
                description=cls.description,
                requires_api_key=cls.requires_api_key,
                is_free=cls.is_free,
                configured=instance.is_configured(),
            )
        )
    return items
