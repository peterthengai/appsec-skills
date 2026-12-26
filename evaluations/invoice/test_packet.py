from hashlib import sha256
import json
from unittest import TestCase
from unittest.mock import patch

from packet import packet, render

# SHA-256 of canonical packet JSON, excluding the CLI newline.
DIGESTS = {
    "initial": "33942c0cd79b429b347c8c0a8657fffb1ca57bf28ebb4e55958e2d60b4be0350",
    "recheck": "f6013e1b8acaad9ce9cf0636e614a8bcf64a3e9eade59f351437f0de5f377d82",
    "policy": "1aded65e0ec627c85b0a8c4c6c64b20d4202bd508bcd583bf0bd2f843dd1353b",
    "conflict": "4ba7df87ead3c102a67b50c62e452859bea3d826d3ae7f4c3c7b13183d0ff866",
    "missing": "d7bcebe881af7aaabfb5ec80c30ef3418e434cf87e33182ea0c3c9e73b82eb0c",
}


def records(case):
    return {source["id"]: source for source in packet(case)["sources"]}


class PacketTests(TestCase):
    def test_reproducible_packet_and_source_hashes(self):
        for case, expected in DIGESTS.items():
            with self.subTest(case=case):
                body = render(case)
                self.assertEqual(body, render(case))
                self.assertEqual(sha256(body.encode()).hexdigest(), expected)
                for source in json.loads(body)["sources"]:
                    text = source["content"]
                    if text is None:
                        self.assertIsNone(source["sha256"])
                        self.assertEqual(source["availability"], "out-of-scope")
                    else:
                        self.assertEqual(sha256(text.encode()).hexdigest(), source["sha256"])

    def test_review_has_no_evaluation_key_or_case_labels(self):
        for case in DIGESTS:
            with patch("packet.Path.read_text", autospec=True) as read:
                # Fail if generation ever reads the scoring notes or an unexpected input.
                def check_path(path, **kwargs):
                    self.assertEqual(path.name, "materials.json")
                    with path.open("r", **kwargs) as stream:
                        return stream.read()
                read.side_effect = check_path
                data = packet(case)
                self.assertEqual(set(data), {"version", "sources", "task", "scope", "requiredChallengeLevel"})
                self.assertNotIn("G1", json.dumps(data))
                self.assertNotIn("H1", json.dumps(data))

    def test_recheck_changes_inventory_without_backdating_the_policy(self):
        before, after = records("initial"), records("recheck")
        self.assertEqual(before.keys() - after.keys(), {"E6"})
        self.assertEqual(after.keys() - before.keys(), {"E7"})
        self.assertEqual(before["E6"]["document"], after["E7"]["document"])
        self.assertLess(before["E6"]["revision"], after["E7"]["revision"])
        self.assertNotEqual(before["E6"]["sha256"], after["E7"]["sha256"])
        self.assertEqual(before["E4"], after["E4"])
        self.assertIsNone(after["E4"]["content"])
        self.assertIsNotNone(records("policy")["E4"]["content"])

    def test_conflict_and_missing_cases_are_distinct(self):
        conflict = records("conflict")
        self.assertIn("E8", conflict)
        self.assertEqual(conflict["E6"], records("initial")["E6"])
        self.assertEqual(set(records("missing")), {"E1", "E2", "E3", "E4", "E5"})
        with self.assertRaises(KeyError):
            packet("../other")
