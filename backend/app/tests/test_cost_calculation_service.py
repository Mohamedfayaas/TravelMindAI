import pytest

from app.services.cost_calculation_service import CostCalculationService


@pytest.mark.parametrize(
    "model",
    ["gemini-2.0-flash", "models/gemini-2.0-flash", "gemini-2.5-flash-lite"],
)
def test_calculates_gemini_text_token_cost_in_usd(model: str) -> None:
    cost = CostCalculationService.calculate_cost(
        provider="gemini",
        model=model,
        input_tokens=1_000,
        output_tokens=500,
    )

    assert cost == pytest.approx(0.0003)


def test_unknown_gemini_model_does_not_use_an_unrelated_models_rate(caplog) -> None:
    cost = CostCalculationService.calculate_cost(
        provider="gemini",
        model="gemini-unknown",
        input_tokens=1_000_000,
        output_tokens=1_000_000,
    )

    assert cost == 0.0
    assert "Gemini pricing is unavailable" in caplog.text
