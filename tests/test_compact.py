from pathlib import Path
from subprocess import CompletedProcess, TimeoutExpired
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from lab import compact
from lab.store import read

RAW = ("def f(x):\r\n    # residual=1.000000000000000000000000000007e-40\r\n"
       "    # unstable\r\n    # negative result\r\n    y = 2j\r\n    return y*x\r\n").encode()
VIEW = b"1-6\n" + RAW.replace(b"\r\n", b"\n")


class CompactTests(TestCase):
    def test_production(self):
        data = b"def f():\n" + b"    # x\n" * 30 + b"    pass\n"
        with mock.patch.object(compact.cops, "verify", return_value=True), \
             mock.patch.object(compact, "invoke", return_value=CompletedProcess([], 0, b"1-32\n"+data, b"")):
            self.assertEqual(compact.preview(data, "symbol", "f", "toy")["backend"], "cops")

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = mock.patch.object(compact, "ROOT", Path(tmp.name))
        root.start()
        self.addCleanup(root.stop)

    def test_lossless(self):
        with mock.patch.object(compact.cops, "verify", return_value=True), \
             mock.patch.object(compact, "invoke", return_value=CompletedProcess([], 0, VIEW, b"")):
            result = compact.preview(RAW, "symbol", "f", "toy", pilot=True)
        self.assertEqual(result["backend"], "cops")
        self.assertEqual(Path(result["original"]).read_bytes(), RAW)
        self.assertIn("unstable", result["view"])
        self.assertIn("000007e-40", result["view"])
        path = Path(result["original"])
        self.assertEqual(compact.execute("recover", path.parent.name)["view"], RAW.decode())
        path.write_bytes(b"tampered")
        with self.assertRaises(ValueError):
            compact.execute("recover", path.parent.name)

    def test_fallback(self):
        for output in (VIEW[:-15], VIEW.replace(b"7e-40", b"8e-40"), VIEW.replace(b"1-6", b"2-7")):
            with mock.patch.object(compact.cops, "verify", return_value=True), \
                 mock.patch.object(compact, "invoke", return_value=CompletedProcess([], 0, output, b"")):
                self.assertEqual(compact.preview(RAW,"symbol","f","x",pilot=True)["backend"], "native")
        with mock.patch.object(compact.cops, "verify", return_value=False):
            self.assertEqual(compact.preview(RAW,"symbol","f","x",pilot=True)["backend"], "native")
        with mock.patch.object(compact.cops, "verify", return_value=True), \
             mock.patch.object(compact,"invoke",side_effect=TimeoutExpired("cops",12)):
            self.assertEqual(compact.preview(RAW,"symbol","f","x",pilot=True)["backend"], "native")

    def test_denied(self):
        for name in ("../test.py", ".git/config", ".env", ".codex/config.toml", "x.exe", "a:secret.py"):
            with self.assertRaises(ValueError):
                compact.source(name)
        with self.assertRaises(ValueError):
            compact.execute("tests", "--help")
        with self.assertRaises(ValueError):
            compact.select(["x"],"find","--ssh")

    def test_logs(self):
        raw = b"FAIL\nTraceback\n" + b"ok\n"*5000 + b"ERROR\nwarning\n"
        def failed(cmd, stdout, **kwargs):
            stdout.write(raw)
            return CompletedProcess(cmd, 1)
        with mock.patch.object(compact.subprocess, "run", side_effect=failed):
            result = compact.execute("tests", native=True)
        self.assertFalse(result["passed"])
        self.assertIn("ERROR", result["view"])
        path = Path(result["original"])
        self.assertEqual(path.read_bytes(), raw)
        self.assertEqual(read(path.parent/"source.json")["exit_code"], 1)

    def test_no_redundant_call(self):
        with mock.patch.object(compact,"invoke") as tool:
            compact.preview(b"short\n", "find", "short", "toy")
            compact.preview(RAW, "symbol", "f", "toy")
            compact.preview(RAW, "symbol", "f", "toy", native=True)
            tool.assert_not_called()
