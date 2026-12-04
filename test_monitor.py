import unittest

from monitor import classify, parse_reading, process


class MonitorTest(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse_reading("25.5\r\n"), 25.5)
        for bad in ("ERR", "", "nan", "999"):
            self.assertIsNone(parse_reading(bad))

    def test_classify(self):
        self.assertEqual([classify(d) for d in (10, 15, 40)], ["STOP", "WARN", "OK"])

    def test_spike_is_filtered(self):
        states = [s for _, s in process(["100", "100", "5", "100"])]
        self.assertEqual(states, ["OK"] * 4)

    def test_fault(self):
        self.assertEqual(list(process(["ERR"])), [(None, "FAULT")])


if __name__ == "__main__":
    unittest.main()
