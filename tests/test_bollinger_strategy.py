import sys
import types
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock


# The generated API client and talipp are runtime dependencies, but these tests
# exercise only pure decision paths and must remain runnable without either
# importing a live client or contacting an external service.
api_stub = types.ModuleType("api")
api_stub.Api = object
api_stub.ApiException = type("ApiException", (Exception,), {})
sys.modules["api"] = api_stub

talipp_stub = types.ModuleType("talipp")
talipp_indicators_stub = types.ModuleType("talipp.indicators")
talipp_indicators_stub.BB = object
talipp_stub.indicators = talipp_indicators_stub
sys.modules["talipp"] = talipp_stub
sys.modules["talipp.indicators"] = talipp_indicators_stub

from src.strategies.bollinger_bands_strategy import bollinger_bands_strategy
from src.utils.market_maker import MarketMaker


class BollingerSignalBoundaryTest(unittest.TestCase):
    def make_strategy(self, previous_price, current_price, previous_band, current_band):
        strategy = object.__new__(bollinger_bands_strategy)
        strategy._values = (previous_price, current_price)
        strategy.bb = [
            SimpleNamespace(lb=previous_band, ub=previous_band),
            SimpleNamespace(lb=current_band, ub=current_band),
        ]
        strategy.market_maker = MagicMock()
        strategy.logger = MagicMock()
        return strategy

    def test_touching_a_band_does_not_trigger_an_order(self):
        cases = (
            (95, 90, 90, "lower band"),
            (105, 110, 110, "upper band"),
        )

        for previous_price, current_price, band, description in cases:
            with self.subTest(description=description):
                strategy = self.make_strategy(previous_price, current_price, band, band)

                strategy._check_and_place_orders(MagicMock())

                strategy.market_maker.cancel_buy_orders.assert_not_called()
                strategy.market_maker.cancel_sell_orders.assert_not_called()
                strategy.market_maker.place_buy_order.assert_not_called()
                strategy.market_maker.place_sell_order.assert_not_called()

    def test_strict_crossing_below_lower_band_places_buy_order(self):
        strategy = self.make_strategy(90, 89, 90, 90)
        strategy.market_maker.get_buy_orders.return_value = []
        candle = SimpleNamespace(base_close=89)

        strategy._check_and_place_orders(candle)

        strategy.market_maker.cancel_sell_orders.assert_called_once_with()
        strategy.market_maker.place_buy_order.assert_called_once_with(89)
        strategy.market_maker.cancel_buy_orders.assert_not_called()


class MarketMakerRiskControlTest(unittest.TestCase):
    def test_buy_order_is_not_submitted_when_balance_is_zero(self):
        api_client = MagicMock()
        api_client.get_balances.return_value = {"lovelace": 0}
        logger = MagicMock()
        config = {
            "POSITION_SIZE_LOVELACES": "1000",
            "BASE_ASSET": "lovelace",
            "TARGET_ASSET": "token",
        }
        market_maker = MarketMaker(api_client, config, logger)

        market_maker.place_buy_order(price=10)

        api_client.place_order.assert_not_called()
        logger.info.assert_any_call(" ⚠️ Insufficient balance to place BUY order! ⚠️")


if __name__ == "__main__":
    unittest.main()
