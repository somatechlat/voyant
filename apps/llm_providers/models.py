"""
LLM Provider Management — Django ORM Models.

Operators configure any industry-standard ``/chat/completions``
wire-protocol LLM provider through screen 18's ONE write surface (O-18). A
fresh install has an EMPTY registry: providers and models are operator config
data, never seeded product content (D-02 · never-seed-a-default law).
"""

from __future__ import annotations

import uuid

from django.db import models


class LLMProvider(models.Model):
    """An operator-configured LLM provider (registry row — never seeded)."""

    STATUS_ACTIVE = "active"
    STATUS_INACTIVE = "inactive"
    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_INACTIVE, "Inactive"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(
        max_length=100,
        unique=True,
        help_text="Provider name as configured by the operator",
    )
    slug = models.SlugField(
        max_length=100,
        unique=True,
        help_text="URL-safe provider identifier as configured by the operator",
    )
    description = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_ACTIVE,
        db_index=True,
    )

    # Connection
    api_base_url = models.CharField(
        max_length=500,
        help_text="Industry-standard `/chat/completions` wire-protocol API base URL",
    )

    # Capabilities
    supports_chat = models.BooleanField(default=True)
    supports_streaming = models.BooleanField(default=True)
    supports_json_mode = models.BooleanField(default=False)
    supports_function_calling = models.BooleanField(default=False)
    supports_vision = models.BooleanField(default=False)
    supports_embeddings = models.BooleanField(default=False)

    # Config
    default_headers = models.JSONField(
        default=dict,
        blank=True,
        help_text='Extra headers: {"X-Custom": "value"}',
    )
    rate_limit_rpm = models.IntegerField(default=0, help_text="Requests per minute (0 = unlimited)")
    timeout_seconds = models.IntegerField(default=30)

    is_system = models.BooleanField(default=False, help_text="System providers cannot be deleted")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "llm_provider"
        ordering = ["name"]

    def __str__(self) -> str:
        return f"Provider({self.name} [{self.status}])"


class LLMModel(models.Model):
    """A specific model available from an LLM provider."""

    STATUS_ACTIVE = "active"
    STATUS_INACTIVE = "inactive"
    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_INACTIVE, "Inactive"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    provider = models.ForeignKey(LLMProvider, on_delete=models.CASCADE, related_name="models")
    name = models.CharField(
        max_length=200, help_text="Governed model id as configured by the operator"
    )
    display_name = models.CharField(max_length=200, blank=True, help_text="Human-readable name")
    description = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_ACTIVE,
        db_index=True,
    )

    # Capabilities
    context_window = models.IntegerField(default=4096, help_text="Max context tokens")
    max_output_tokens = models.IntegerField(default=4096, help_text="Max completion tokens")
    supports_vision = models.BooleanField(default=False)
    supports_function_calling = models.BooleanField(default=False)
    supports_json_mode = models.BooleanField(default=False)
    supports_reasoning = models.BooleanField(
        default=False,
        help_text="Supports reasoning/chain-of-thought",
    )

    # Pricing (per 1M tokens)
    input_price = models.FloatField(default=0.0, help_text="Price per 1M input tokens ($)")
    output_price = models.FloatField(default=0.0, help_text="Price per 1M output tokens ($)")

    # Usage
    is_default = models.BooleanField(default=False, help_text="Default model for this provider")
    use_count = models.PositiveIntegerField(default=0)
    avg_latency_ms = models.FloatField(default=0.0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "llm_model"
        ordering = ["provider", "name"]
        unique_together = [("provider", "name")]

    def __str__(self) -> str:
        return f"{self.provider.name}/{self.name}"


class ActiveLLMConfig(models.Model):
    """Singleton model storing which provider+model is currently active for each purpose."""

    PURPOSE_INTENT = "intent"
    PURPOSE_ANALYSIS = "analysis"
    PURPOSE_SCRAPER = "scraper"
    PURPOSE_GENERAL = "general"
    PURPOSE_CHOICES = [
        (PURPOSE_INTENT, "Intent Engine"),
        (PURPOSE_ANALYSIS, "Data Analysis"),
        (PURPOSE_SCRAPER, "Scraper AI"),
        (PURPOSE_GENERAL, "General"),
    ]

    purpose = models.CharField(max_length=50, choices=PURPOSE_CHOICES, primary_key=True)
    provider = models.ForeignKey(LLMProvider, on_delete=models.SET_NULL, null=True)
    model = models.ForeignKey(LLMModel, on_delete=models.SET_NULL, null=True)
    temperature = models.FloatField(default=0.1)
    max_tokens = models.IntegerField(default=4096)
    timeout_seconds = models.IntegerField(default=30)

    class Meta:
        db_table = "llm_active_config"

    def __str__(self) -> str:
        return f"{self.purpose}: {self.provider}/{self.model}"


class AmbiguousDefaultModelError(Exception):
    """Two or more default models exist for one provider.

    Deterministic truth law: resolution must NEVER pick arbitrarily between two
    defaults. The write surface keeps one default per provider (transactional
    clear, last explicit write wins); rows that predate that enforcement can
    still hold two, so every resolution path refuses honestly with this error
    naming the ambiguity — never a silent ``.first()``, never a fabricated pick.
    """


def resolve_default_model(provider: LLMProvider) -> LLMModel | None:
    """The provider's single usable default model, or ``None`` when there is none.

    * Zero ``is_default`` rows (or a single INACTIVE one) is an honest absence:
      ``None`` — no placeholder model name is ever fabricated.
    * Exactly one active ``is_default`` row: that row.
    * TWO OR MORE ``is_default`` rows (any status): raises
      :class:`AmbiguousDefaultModelError` naming the provider and the
      conflicting model ids — resolution refuses rather than picks arbitrarily.
    """
    defaults = list(provider.models.filter(is_default=True).order_by("created_at", "id"))  # type: ignore[attr-defined]
    if len(defaults) > 1:
        names = ", ".join(repr(model.name) for model in defaults)
        raise AmbiguousDefaultModelError(
            f"provider {provider.slug!r} has {len(defaults)} default models "
            f"({names}) — is_default must be unique per provider; refusing to "
            f"pick arbitrarily (deterministic truth law). Fix the rows through "
            f"screen 18's write surface (set one default to move it)."
        )
    if not defaults:
        return None
    model = defaults[0]
    return model if model.status == model.STATUS_ACTIVE else None
