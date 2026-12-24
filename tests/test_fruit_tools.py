# 고친 것이 다시 망가지지 않았는지 확인하는 시험입니다. 저장소 폴더에서 실행합니다.
#     python -m unittest discover tests
# tensorflow 가 없으면 모델이 필요한 시험은 건너뜁니다.
import csv
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np
from PIL import Image

import fruit_report
import fruit_tools

HAS_MODEL = importlib.util.find_spec("tensorflow") is not None
NFD_APPLE = unicodedata.normalize("NFD", "사과")


def run(*args, encoding="utf-8"):
    env = {**os.environ, "PYTHONIOENCODING": encoding, "PYTHONDONTWRITEBYTECODE": "1"}
    done = subprocess.run([sys.executable, *map(str, args)], cwd=ROOT, env=env, capture_output=True)
    return done.returncode, done.stdout.decode(encoding).replace("\r\n", "\n"), done.stderr.decode(encoding, "replace")


class TempFolder(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)

    def save(self, name, image, **options):
        path = self.dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        image.save(path, **options)
        return path

    def write(self, name, data):
        path = self.dir / name
        path.write_bytes(data)
        return path


class PhotoTest(TempFolder):
    def test_too_big(self):
        big = self.save("큰사진.png", Image.new("1", (14000, 13000)))
        with self.assertRaisesRegex(fruit_tools.PhotoError, "사진이 너무 큽니다"):
            fruit_tools.open_rgb(big)

    def test_no_english_warning(self):
        photo = self.save("조금큰사진.png", Image.new("1", (10000, 9000)))
        code = f"import fruit_tools; from pathlib import Path; print(fruit_tools.open_rgb(Path({str(photo)!r})).size)"
        self.assertEqual(run("-c", code), (0, "(10000, 9000)\n", ""))

    def test_rotation(self):
        # 왼쪽이 빨강, 오른쪽이 파랑인 사진에 '시계 방향으로 90도 돌려 보세요'(6) 를 적으면 위쪽이 빨강이 됩니다.
        image = Image.new("RGB", (40, 20), "blue")
        image.paste("red", (0, 0, 20, 20))
        exif = Image.Exif()
        exif[0x0112] = 6
        opened = fruit_tools.open_rgb(self.save("눕힌사진.png", image, exif=exif))
        self.assertEqual((opened.size, opened.getpixel((10, 5)), opened.getpixel((10, 35))),
                         ((20, 40), (255, 0, 0), (0, 0, 255)))

    def test_transparent_becomes_white(self):
        clear = {"RGBA": (0, 255, 0, 0), "LA": (0, 0)}
        photos = [self.save(f"{mode}.png", Image.new(mode, (4, 4), color)) for mode, color in clear.items()]
        photos.append(self.save("P.png", Image.new("P", (4, 4), 0), transparency=0))
        photos.append(self.save("RGB.png", Image.new("RGB", (4, 4), (0, 255, 0)), transparency=(0, 255, 0)))
        for path in photos:
            self.assertEqual(fruit_tools.open_rgb(path).getpixel((0, 0)), (255, 255, 255), path.name)

    def test_16bit_gray(self):
        path = self.save("16비트.png", Image.fromarray(np.full((4, 4), 128 * 257, dtype=np.uint16)))
        self.assertEqual(fruit_tools.open_rgb(path).getpixel((0, 0)), (128, 128, 128))

    def test_unreadable(self):
        heic = b"\0\0\0\x18ftypheic" + b"\0" * 50
        for name, data, reason in (("글자.jpg", b"hello", "읽을 수 없는"), ("빈파일.png", b"", "읽을 수 없는"),
                                   ("아이폰.heic", heic, "heic"), ("이름만바꾼아이폰.jpg", heic, "heic")):
            with self.assertRaisesRegex(fruit_tools.PhotoError, reason, msg=name):
                fruit_tools.open_rgb(self.write(name, data))

    def test_no_permission(self):
        # 다른 프로그램이 잠근 파일처럼, 있는데 열 수 없는 사진입니다. (관리자로 실행해도 확인되게 흉내 냅니다)
        photo = self.save("잠긴사진.jpg", Image.new("RGB", (4, 4)))
        with mock.patch("builtins.open", side_effect=PermissionError(13, "Permission denied")):
            with self.assertRaisesRegex(fruit_tools.PhotoError, "열 권한이 없는"):
                fruit_tools.open_rgb(photo)
            self.assertFalse(fruit_tools.is_heic(photo))


class FolderTest(TempFolder):
    def test_folder_without_permission(self):
        with mock.patch.object(Path, "iterdir", side_effect=PermissionError(13, "Permission denied")):
            with self.assertRaisesRegex(SystemExit, "폴더를 열 수 없습니다"):
                fruit_tools.list_photos(self.dir)

    def test_find_decomposed_names(self):
        try:
            self.save(f"{NFD_APPLE}/{NFD_APPLE} (1).png", Image.new("RGB", (4, 4)))
        except OSError as e:
            self.skipTest(f"이 디스크에는 NFD 이름을 만들 수 없습니다: {e}")
        self.assertTrue(fruit_tools.find_path(self.dir / "사과" / "사과 (1).png").is_file())
        missing = self.dir / "사과" / "없음.png"
        self.assertEqual(fruit_tools.find_path(missing), missing)

    def test_order_and_left_out(self):
        for name in ("사과 (10).jpg", "사과 (2).WEBP", f"{NFD_APPLE} (3).gif", "나.bmp", "아이폰.heic", "메모.txt"):
            self.write(name, b"x")
        (self.dir / "하위").mkdir()
        photos, left_out = fruit_tools.list_photos(self.dir)
        self.assertEqual([fruit_tools.nfc(p.name) for p in photos], ["나.bmp", "사과 (2).WEBP", "사과 (3).gif", "사과 (10).jpg"])
        self.assertIn("하위 폴더 1개, 읽지 않는 형식의 그림 1장(heic)", left_out)
        self.assertEqual(fruit_tools.list_photos(ROOT / "사과사진")[1], "")


class LabelTest(TempFolder):
    def read(self, text, encoding="utf-8"):
        return fruit_tools.read_labels(self.write("labels.txt", text.encode(encoding)))

    def test_encodings(self):
        for encoding in ("utf-8", "utf-8-sig", "cp949"):
            self.assertEqual(self.read("0 사과\r\n1 오렌지\r\n", encoding), ["사과", "오렌지"], encoding)

    def test_only_numbers_are_removed(self):
        self.assertEqual(self.read("빨간 사과\n10 초록 사과 \n\n"), ["빨간 사과", "초록 사과"])

    def test_same_name_stops(self):
        with self.assertRaisesRegex(SystemExit, "같은 이름이 두 번 이상 있습니다: 과일"):
            self.read("0 과일\n1 과일\n")

    def test_empty_stops(self):
        with self.assertRaisesRegex(SystemExit, "이름이 없습니다"):
            self.read("\n \n")

    def test_match_folder(self):
        labels = ["사과", "사과나무", "Apple"]
        for folder, answer in (("사과사진", "사과"), (NFD_APPLE, "사과"), ("사과나무 사진", "사과나무"), ("apple", "Apple"), ("풋사과", None)):
            self.assertEqual(fruit_tools.match_label(folder, labels), answer)


class AnswerTest(unittest.TestCase):
    def test_tie(self):
        self.assertIn("비김: 사과, 오렌지", fruit_tools.tie_note(np.array([0.5, 0.5]), ["사과", "오렌지"]))
        self.assertEqual(fruit_tools.tie_note(np.array([0.4999, 0.5001]), ["사과", "오렌지"]), "")

    def test_pip_name(self):
        message = fruit_tools.explain_import_error(ModuleNotFoundError("No module named 'PIL'", name="PIL"))
        self.assertIn("필요한 패키지(pillow)가 설치되어 있지 않습니다.", message)


class ReportTest(TempFolder):
    labels = ["사과", "<b>귤</b>"]

    def rows(self):
        row = {"folder": "=사과", "name": "+1.jpg", "answer": "사과", "guess": "<b>귤</b>", "sure": 0.8, "right": False,
               "tie": "", "problem": "", "probs": [0.2, 0.8], "thumbnail": fruit_report.thumbnail(Image.new("RGB", (224, 224)))}
        return [row, {**row, "name": "맞음.jpg", "guess": "사과", "right": True}]

    def test_csv(self):
        path = self.dir / "표.csv"
        fruit_report.save_csv(path, self.rows(), self.labels)
        self.assertTrue(path.read_bytes().startswith(b"\xef\xbb\xbf"))
        with open(path, encoding="utf-8-sig", newline="") as f:
            lines = list(csv.reader(f))
        self.assertEqual(lines[1][:6], ["'=사과", "'+1.jpg", "사과", "<b>귤</b>", "틀림", "80.00"])

    def test_html(self):
        path = self.dir / "보고서.html"
        fruit_report.save_html(path, self.rows(), self.labels, ["<i>뺀 폴더</i>"], ["알림"], datetime(2026, 1, 2))
        page = path.read_text(encoding="utf-8")
        self.assertIn("2장 중 1장을 맞혔습니다", page)
        self.assertEqual(page.count('class="tag">정답은 사과'), 1)
        self.assertNotIn("<b>귤", page)
        self.assertNotIn("<i>", page)

    def test_table_width(self):
        table = fruit_report.count_table(self.rows(), self.labels)
        self.assertEqual(table[1], ["사과", "1", "1", "2장 중 1장"])
        self.assertEqual(fruit_report.pad("사과a"), 5)
        self.assertEqual(fruit_report.pad("사과", 6), "사과  ")


@unittest.skipUnless(HAS_MODEL, "tensorflow 가 없습니다")
class ProgramTest(TempFolder):
    def example(self, command):
        """README.md 에서 명령 바로 아래에 적힌 출력 예시를 꺼냅니다."""
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        return re.search(rf"```bash\n{re.escape(command)}\n```\n(?:\n[^`\n]+\n)*\n```\n(.*?)```", readme, re.S)[1]

    def test_same_as_readme(self):
        for command in ("python main37-1.py", "python main37-2.py", "python main37-2.py 과일이아닌사진"):
            self.assertEqual(run(*command.split()[1:]), (0, self.example(command), ""), command)

    def test_folder_with_problems(self):
        # 묶음(32장) 경계를 넘어도 순서가 그대로이고, cp949 화면에서도 멈추지 않아야 합니다.
        for i in range(1, 34):
            shutil.copy(ROOT / ("사과사진/사과 (7).jpg" if i % 2 else "오렌지사진/오렌지 (3).jpg"), self.dir / f"{NFD_APPLE} ({i}).jpg")
        self.save("사과 (32.5).png", Image.new("1", (14000, 13000)))
        self.write("아이폰.heic", b"x")
        (self.dir / "하위").mkdir()
        code, out, err = run("main37-2.py", self.dir, encoding="cp949")
        self.assertEqual((code, err), (0, ""))
        lines = out.splitlines()
        self.assertEqual([re.match(r"사과 \(([\d.]+)\)", line)[1] for line in lines[1:35]], [*map(str, range(1, 33)), "32.5", "33"])
        self.assertTrue(all(("→ 사과" if i % 2 else "→ 오렌지") in lines[i] for i in range(1, 33)))
        self.assertIn("건너뜀 (사진이 너무 큽니다", lines[33])
        self.assertEqual(lines[35], "결과: 사과 17장, 오렌지 16장, 건너뜀 1장")
        self.assertTrue(lines[36].startswith("분류하지 않고 남긴 것: 하위 폴더 1개"))

    def test_one_big_photo(self):
        code, out, err = run("main37-1.py", self.save("큰사진.png", Image.new("1", (14000, 13000))))
        self.assertEqual((code, out), (1, ""))
        self.assertTrue(err.startswith("사진이 너무 큽니다"), err)

    def test_score(self):
        for source, target in (("사과사진/사과 (1).jpg", "사과/가.jpg"), ("오렌지사진/오렌지 (1).jpg", "사과/나.jpg"),
                               ("오렌지사진/오렌지 (2).jpg", "오렌지 모음/다.jpg"), ("검증용사진/A(1).jpg", "모름/라.jpg")):
            (self.dir / target).parent.mkdir(exist_ok=True)
            shutil.copy(ROOT / source, self.dir / target)
        self.write("사과/망가진.jpg", b"x")
        for i in range(40):  # 묶음(32장) 경계를 넘어도 사진과 답이 어긋나지 않아야 합니다.
            shutil.copy(ROOT / f"오렌지사진/오렌지 ({i % 10 + 1}).jpg", self.dir / f"오렌지 모음/{i}.jpg")
        code, out, err = run("main37-3.py", self.dir)
        saved = [Path(p) for p in re.findall(r": (.+\.(?:csv|html))$", out, re.M)]
        for path in saved:
            self.addCleanup(path.unlink)
        self.assertEqual((code, err, len(saved)), (0, "", 2), out)
        self.assertIn("정답률 97.6% (43장 중 42장 맞힘)", out)
        self.assertIn("틀린 사진: 1장\n  사과/나.jpg  정답 사과, 모델 답 오렌지", out)
        self.assertIn("모름 폴더: 모델이 아는 이름(사과, 오렌지)으로 시작하지 않습니다.", out)
        self.assertIn("사과/망가진.jpg: 사진으로 읽을 수 없는 파일입니다", out)


if __name__ == "__main__":
    unittest.main()
