from __future__ import annotations

import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "scripts" / "pindou_run.py"
POSIX_RUNNER = ROOT / "scripts" / "pindou_run.sh"
EXAMPLE = ROOT / "examples" / "back_to_the_future_input.png"


def png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()[:24]
    if data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        raise AssertionError(f"not a PNG file: {path}")
    return struct.unpack(">II", data[16:24])


class CompatibilityTest(unittest.TestCase):
    def test_runner_ignores_poisoned_pythonpath_and_preserves_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            poison = tmp_path / "poison"
            (poison / "PIL").mkdir(parents=True)
            (poison / "PIL" / "__init__.py").write_text(
                "raise RuntimeError('poisoned PYTHONPATH was imported')\n",
                encoding="utf-8",
            )
            out = tmp_path / "sample"
            env = os.environ.copy()
            env["PYTHONPATH"] = str(poison)

            result = subprocess.run(
                [
                    sys.executable,
                    str(RUNNER),
                    str(EXAMPLE),
                    "--grid",
                    "58",
                    "--colors",
                    "40",
                    "--cell",
                    "24",
                    "--out",
                    str(out),
                ],
                env=env,
                text=True,
                capture_output=True,
                timeout=120,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("grid: (58, 58)", result.stdout)
            self.assertIn("colors used: 22", result.stdout)
            self.assertIn("total beads: 3364", result.stdout)

            pattern = Path(f"{out}_pattern.png")
            preview = Path(f"{out}_preview_pixelated.png")
            legend = Path(f"{out}_legend.png")
            for artifact in (pattern, preview, legend):
                self.assertTrue(artifact.is_file())
                self.assertGreater(artifact.stat().st_size, 0)

            self.assertEqual(png_size(pattern), (58 * 24, 58 * 24))
            self.assertEqual(png_size(preview), (58 * 24, 58 * 24))
            self.assertEqual(png_size(legend)[0], 460)

    @unittest.skipIf(os.name == "nt", "POSIX launcher test")
    def test_posix_runner_clears_python_environment_before_startup(self) -> None:
        env = os.environ.copy()
        env["PYTHONHOME"] = "/definitely/not/a/python/home"
        env["PYTHONPATH"] = "/definitely/not/a/python/path"
        env["PINDOU_PYTHON"] = sys.executable

        result = subprocess.run(
            ["sh", str(POSIX_RUNNER), "--help"],
            env=env,
            text=True,
            capture_output=True,
            timeout=30,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--grid", result.stdout)


if __name__ == "__main__":
    unittest.main()
