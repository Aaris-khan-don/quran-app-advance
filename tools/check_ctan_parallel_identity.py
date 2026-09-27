#!/usr/bin/env python3
"""Offline regressions for false parallel-narration matches found during acquisition."""
from __future__ import annotations

import unittest

from ctan_parallel_identity import parallel_narration_identity as identity


class ParallelNarrationIdentityChecks(unittest.TestCase):
    def test_same_complete_narration_with_different_outer_chain(self):
        # Darimi 20 and CTAN Muslim 5939: same named narrator and complete wording.
        narration = (
            "عن جابر بن سمرة قال قال رسول الله صلى الله عليه وسلم "
            "إني لأعرف حجرا بمكة كان يسلم علي قبل أن أبعث إني لأعرفه الآن"
        )
        left = "حدثنا محمد بن سعيد عن سماك " + narration
        right = "حدثنا أبو بكر بن أبي شيبة عن إبراهيم عن سماك " + narration
        self.assertIsNotNone(identity(left))
        self.assertEqual(identity(left), identity(right))

    def test_same_saying_different_companion_is_rejected(self):
        # The discarded Darimi 227 proposal had Ibn Abbas vs Abu Hurairah.
        body = (
            "قال قال رسول الله صلى الله عليه وسلم من يرد الله به خيرا "
            "يفقهه في الدين وإنما أنا قاسم والله يعطي"
        )
        left = "حدثنا سعيد عن ابن عباس " + body
        right = "حدثنا محمد عن أبي هريرة " + body
        self.assertIsNotNone(identity(left))
        self.assertNotEqual(identity(left), identity(right))

    def test_shared_last_speech_does_not_erase_earlier_context(self):
        ending = "قال رسول الله إن الله رفيق يحب الرفق ويعطي عليه ما لا يعطي على العنف"
        short = "حدثنا حماد عن عبد الله بن مغفل " + ending
        long = ("حدثنا حماد عن عبد الله بن مغفل قال كنت مع رسول الله "
                "في سفر فرأيت منه أمرا ثم " + ending)
        self.assertIsNotNone(identity(short))
        self.assertNotEqual(identity(short), identity(long))

    def test_about_phrase_is_not_mistaken_for_a_named_narrator(self):
        ending = (
            "فقال سمعت رسول الله صلى الله عليه وسلم يقول ركعة من آخر الليل "
            "وسألت ابن عمر فقال سمعت رسول الله يقول ركعة من آخر الليل"
        )
        left = "حدثنا قتادة عن أبي مجلز قال سألت ابن عباس عن الوتر " + ending
        right = "حدثنا قتادة عن راو آخر قال سألت ابن عباس عن الوتر " + ending
        self.assertIn("أبي مجلز".replace("أ", "ا"), identity(left) or "")
        self.assertNotEqual(identity(left), identity(right))

    def test_no_partial_ending(self):
        short = (
            "حدثنا فلان عن عبد الله بن مغفل قال قال رسول الله "
            "إن الله رفيق يحب الرفق ويعطي عليه ما لا يعطي على العنف"
        )
        self.assertNotEqual(identity(short), identity(short + " ولا على ما سواه"))

    def test_unnamed_narrator_does_not_prove_identity(self):
        body = (
            "قال قال رسول الله إن الله رفيق يحب الرفق ويعطي عليه "
            "ما لا يعطي على العنف"
        )
        self.assertIsNone(identity("حدثنا فلان عن أبيه " + body))
        self.assertIsNone(identity("حدثنا فلان عن رجل " + body))


if __name__ == "__main__":
    unittest.main()
