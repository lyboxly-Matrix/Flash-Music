import unittest
from metadata_text import repair_legacy_id3, read_metadata


class LegacyTextTests(unittest.TestCase):
    def test_confirmed_gbk_cases(self):
        for good in ('01.天马座的幻想', '我爱台妹', '母老虎', '15.地球仪', '藤田恵美'):
            self.assertEqual(repair_legacy_id3(good.encode('gbk').decode('latin1'), good), good)
        self.assertEqual(repair_legacy_id3('藤田恵美'.encode('gbk').decode('latin1')), '藤田恵美')

    def test_valid_names_are_preserved(self):
        for good in ('Moon River', 'MC HotDog', 'Björk', 'François', 'Sigur Rós',
                     'ÄÖÜß', '天马座的幻想', '藤田恵美', 'Solveig Slettahjell'):
            self.assertEqual(repair_legacy_id3(good), good)

    def test_uncertain_or_truncated_text_is_preserved(self):
        self.assertEqual(repair_legacy_id3('\xce\xd2\xb0'), '\xce\xd2\xb0')

    def test_missing_file_falls_back(self):
        self.assertEqual(read_metadata('missing/正常歌名.mp3'), ('正常歌名', ''))


if __name__ == '__main__':
    unittest.main()
