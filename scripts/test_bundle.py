import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

BUNDLE = Path(__file__).resolve().with_name("bundle.py")


class BundleTest(unittest.TestCase):
    def test_icon_limit_includes_data_uri_prefix_and_base64_padding(self):
        # The 22-byte prefix leaves room for 16,378 four-byte Base64 groups.
        for size, expected in [(49134, 65534), (49135, 65538)]:
            with self.subTest(size=size), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                backend = root / "example"
                backend.mkdir()
                (backend / "spec.yaml").write_text(
                    "backend_name: example\nversion_configs: {v1: {image_name: example:v1}}\n"
                )
                (backend / "logo.png").write_bytes(b"x" * size)
                result = subprocess.run(
                    [sys.executable, "-I", str(BUNDLE)],
                    cwd=root,
                    capture_output=True,
                    text=True,
                )
                output = root / "dist/community-inference-backends.yaml"
                if expected <= 65535:
                    self.assertEqual(result.returncode, 0, result.stderr)
                    icon = yaml.safe_load(output.read_text())[0]["icon"]
                    self.assertEqual(len(icon.encode("ascii")), expected)
                else:
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(f"{expected} bytes", result.stderr)
                    self.assertIn("65535-byte TEXT limit", result.stderr)
                    self.assertFalse(output.exists())

    def test_invalid_backend_fails_the_whole_bundle(self):
        for error in (
            "spec.yaml",
            "logo.png",
            "duplicate backend_name",
            "missing image_name",
            "unknown default_version",
        ):
            with self.subTest(error=error), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                for name in ("first", "second"):
                    backend = root / name
                    backend.mkdir()
                    spec = {
                        "backend_name": name,
                        "version_configs": {"v1": {"image_name": "example:v1"}},
                    }
                    if name == "second":
                        if error == "duplicate backend_name":
                            spec["backend_name"] = "first"
                        elif error == "missing image_name":
                            spec["version_configs"]["v2"] = {}
                        elif error == "unknown default_version":
                            spec["default_version"] = "v2"
                    (backend / "spec.yaml").write_text(yaml.safe_dump(spec))
                    (backend / "logo.png").write_bytes(b"logo")
                if error == "spec.yaml":
                    (root / "second/spec.yaml").unlink()
                elif error == "logo.png":
                    (root / "second/logo.png").rename(root / "second/logo.svg")

                result = subprocess.run(
                    [sys.executable, "-I", str(BUNDLE)],
                    cwd=root,
                    capture_output=True,
                    text=True,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(error, result.stderr)
                self.assertFalse((root / "dist/community-inference-backends.yaml").exists())


if __name__ == "__main__":
    unittest.main()
