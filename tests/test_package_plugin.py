import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))

from package_plugin import zip_suffix


def elf_header(machine: int) -> bytes:
    return b"\x7fELF\x02\x01" + bytes(12) + machine.to_bytes(2, "little")


class ZipSuffixTests(unittest.TestCase):
    def suffix_for(self, header: bytes) -> str:
        with tempfile.TemporaryDirectory() as directory:
            player = Path(directory) / "mpv"
            player.write_bytes(header)
            return zip_suffix(player)

    def test_names_zip_after_bundled_player_architecture(self):
        self.assertEqual(self.suffix_for(elf_header(0x3E)), "")
        self.assertEqual(self.suffix_for(elf_header(0xB7)), "-arm64")

    def test_rejects_unknown_or_non_elf_player(self):
        with self.assertRaises(SystemExit):
            self.suffix_for(elf_header(0x28))
        with self.assertRaises(SystemExit):
            self.suffix_for(b"#!/bin/sh\n" + bytes(16))


if __name__ == "__main__":
    unittest.main()
