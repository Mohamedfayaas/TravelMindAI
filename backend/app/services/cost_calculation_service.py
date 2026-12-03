"""Cost calculation service for AI API usage tracking."""
from __future__ import annotations

import logging
from typing import Optional

logger = logging.getLogger(__name__)

# OpenAI pricing per 1K tokens (as of July 2024)
# Update these as pricing changes
OPENAI_PRICING = {
    "gpt-4": {
        "input": 0.03,      # $0.03 per 1K input tokens
        "output": 0.06,     # $0.06 per 1K output tokens
    },
    "gpt-4-turbo": {
        "input": 0.01,
        "output": 0.03,
    },
    "gpt-4-vision": {
        "input": 0.01,
        "output": 0.03,
    },
    "gpt-3.5-turbo": {
        "input": 0.0005,
        "output": 0.0015,
    },
}

# Gemini API standard text pricing per 1M tokens in USD.
# Source: https://ai.google.dev/gemini-api/docs/pricing
GEMINI_PRICING = {
    "gemini-2.0-flash": {
        "input": 0.10,
        "output": 0.40,
    },
    "gemini-2.5-flash-lite": {
        "input": 0.10,
        "output": 0.40,
    },
}


class CostCalculationService:
    """Calculate costs for AI API usage."""

    @staticmethod
    def calculate_openai_cost(
        model: str,
        input_tokens: int,
        output_tokens: int,
    ) -> float:
        """Calculate cost for OpenAI API usage.

        Args:
            model: Model name (e.g., 'gpt-4', 'gpt-3.5-turbo')
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens

        Returns:
            Cost in USD (float)
        """
        pricing = OPENAI_PRICING.get(model)
        if not pricing:
            logger.warning(f"Unknown model: {model}. Using gpt-3.5-turbo pricing as fallback.")
            pricing = OPENAI_PRICING["gpt-3.5-turbo"]

        input_cost = (input_tokens / 1000) * pricing["input"]
        output_cost = (output_tokens / 1000) * pricing["output"]
        total_cost = input_cost + output_cost

        logger.debug(
            f"Cost calculation: model={model}, input={input_tokens}, "
            f"output={output_tokens}, cost=${total_cost:.6f}"
        )
        return total_cost

    @staticmethod
    def calculate_cost(
        provider: str,
        model: str,
        input_tokens: int,
        output_tokens: int,
    ) -> float:
        """Calculate cost for any AI provider.

        Args:
            provider: AI provider ('openai', 'gemini', etc.)
            model: Model name
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens

        Returns:
            Cost in USD (float)
        """
        if provider == "openai":
            return CostCalculationService.calculate_openai_cost(
                model, input_tokens, output_tokens
            )
        elif provider == "gemini":
            normalized_model = model.removeprefix("models/").lower()
            pricing = GEMINI_PRICING.get(normalized_model)
            if not pricing:
                logger.warning(
                    "Gemini pricing is unavailable for model %s; reporting zero "
                    "rather than applying an unrelated model's rate.",
                    model,
                )
                return 0.0

            total_cost = (
                input_tokens * pricing["input"] / 1_000_000
                + output_tokens * pricing["output"] / 1_000_000
            )
            logger.debug(
                "Gemini cost estimate: model=%s, input=%s, output=%s, cost=$%.8f",
                model,
                input_tokens,
                output_tokens,
                total_cost,
            )
            return total_cost
        else:
            logger.warning(f"Unknown provider: {provider}. Returning 0.")
            return 0.0
