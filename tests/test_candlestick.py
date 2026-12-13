import unittest

from src.models.candlestick import Candlestick


class CandlestickInputValidationTest(unittest.TestCase):
    def test_non_dictionary_input_raises_value_error(self):
        for value in (None, [], "not a mapping", 1):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "data must be a dictionary"):
                    Candlestick(value)


if __name__ == "__main__":
    unittest.main()
