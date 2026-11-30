import os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import control as C


class T(unittest.TestCase):
    def test_control_detected_main_not(self):
        r = C.run("t-main", "t-ctl", n=60)
        self.assertTrue(r["control"]["FAIL"])
        self.assertFalse(r["main"]["FAIL"])
        self.assertEqual(r["verdict"], "PASS")


if __name__ == "__main__":
    unittest.main()
