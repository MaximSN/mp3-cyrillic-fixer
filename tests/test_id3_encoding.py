import tempfile
import unittest
from pathlib import Path

from mutagen.id3 import COMM, Encoding, ID3, TIT2

from app.id3_fixer import _id3_save_settings, _inspect_or_repair_frame


class ID3EncodingTests(unittest.TestCase):
    def _check_encoding(self, version, expected_encoding):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tags.mp3"
            tags = ID3()
            tags.add(TIT2(encoding=Encoding.LATIN1, text=["Ãðóïïà êðîâè"]))
            tags.add(COMM(
                encoding=Encoding.LATIN1,
                lang="rus",
                desc="Ãëàâíîå",
                text=["Ãðóïïà êðîâè"]
            ))
            tags.save(str(path), v2_version=version)

            tags = ID3(str(path))
            save_version, target_encoding = _id3_save_settings(tags)
            self.assertEqual(save_version, version)

            changes = []
            for frame in tags.values():
                changes.extend(_inspect_or_repair_frame(
                    frame,
                    apply=True,
                    target_encoding=target_encoding
                ))

            self.assertEqual(len(changes), 3)
            tags.save(str(path), v2_version=save_version)

            repaired = ID3(str(path))
            self.assertEqual(repaired["TIT2"].text, ["Группа крови"])
            comment = repaired.getall("COMM")[0]
            self.assertEqual(comment.desc, "Главное")
            self.assertEqual(comment.text, ["Группа крови"])
            self.assertEqual(repaired["TIT2"].encoding, expected_encoding)
            self.assertEqual(comment.encoding, expected_encoding)

    def test_v23_uses_utf16_for_repaired_text(self):
        self._check_encoding(3, Encoding.UTF16)

    def test_v24_uses_utf8_for_repaired_text(self):
        self._check_encoding(4, Encoding.UTF8)


if __name__ == "__main__":
    unittest.main()
