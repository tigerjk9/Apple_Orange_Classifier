# 37-3. 인공지능 사과와 오렌지 구분하기 - 정답률 시험
# 정답을 아는 사진을 모델에게 보여 주고, 몇 장을 맞히는지 셉니다. 결과는 표(CSV)와 보고서(HTML)로도 저장합니다.
#
# 실행:  python main37-3.py              -> 사과사진, 오렌지사진 폴더로 시험합니다.
#        python main37-3.py 시험사진      -> 시험사진 안의 하위 폴더 이름(사과, 오렌지 등)이 정답입니다.
import sys
from datetime import datetime

from fruit_tools import (PhotoError, base_dir, check_model_files, find_path, list_photos, load_model,
                         match_label, natural_key, nfc, open_rgb, read_labels, tie_note)
from fruit_report import LOW, count_table, pad, save_csv, save_html, thumbnail
from PIL import Image, ImageOps
import numpy as np

check_model_files()
labels = read_labels()

# 1. 시험 볼 폴더를 고르고, 폴더 이름으로 정답을 정합니다.
left_out = []
if len(sys.argv) > 1:
    test_dir = find_path(sys.argv[1])
    if not test_dir.is_dir():
        sys.exit(f"시험 사진 폴더를 찾을 수 없습니다: {nfc(test_dir)}")
    folders = sorted((p for p in test_dir.iterdir() if p.is_dir() and not p.name.startswith(".")), key=natural_key)
    loose, _ = list_photos(test_dir)
    if loose:
        left_out.append(f"하위 폴더에 넣지 않은 사진 {len(loose)}장: 정답을 알 수 없습니다.")
else:
    folders = [p for p in (find_path(base_dir / "사과사진"), find_path(base_dir / "오렌지사진")) if p.is_dir()]

tests = []  # (사진 경로, 폴더 이름, 정답)
for folder in folders:
    name, answer = nfc(folder.name), match_label(folder.name, labels)
    if answer is None:
        left_out.append(f"{name} 폴더: 모델이 아는 이름({', '.join(labels)})으로 시작하지 않습니다.")
        continue
    photos, others = list_photos(folder)
    tests += [(path, name, answer) for path in photos]
    print(f"{name} 폴더의 사진 {len(photos)}장 → 정답은 {answer}")
    if others:
        left_out.append(f"{name} 폴더: {others}")
if not tests:
    print(*left_out, sep="\n")
    sys.exit("시험 볼 사진이 없습니다. 폴더 안에 정답 이름으로 하위 폴더를 만들고 사진을 넣어 주세요.\n"
             f"    예) 시험사진/{labels[0]}/사진1.jpg, 시험사진/{labels[-1]}/사진2.jpg")

# 2. 모델에게 사진을 보여 주고 답을 받습니다. (37-2 와 같은 계산입니다)
model = load_model(labels)
resample = Image.Resampling.LANCZOS if hasattr(Image, "Resampling") else Image.LANCZOS
rows = []
for start in range(0, len(tests), 32):
    batch = tests[start:start + 32]
    data = np.zeros(shape=(len(batch), 224, 224, 3), dtype=np.float32)
    for i, (path, folder_name, answer) in enumerate(batch):
        row = {"folder": folder_name, "name": nfc(path.name), "answer": answer, "problem": ""}
        rows.append(row)
        try:
            image = ImageOps.fit(open_rgb(path), (224, 224), resample)
        except PhotoError as e:
            row["problem"] = str(e)
            continue
        row["thumbnail"] = thumbnail(image)
        data[i] = (np.asarray(image).astype(np.float32) / 127.0) - 1
    for row, prediction in zip(rows[start:], model.predict(data, verbose=0)):
        best = int(np.argmax(prediction))
        row.update(probs=prediction, guess=labels[best], sure=float(prediction[best]),
                   right=labels[best] == row["answer"], tie=tie_note(prediction, labels))

# 3. 채점합니다. 읽지 못한 사진은 세지 않습니다.
left_out += [f"{r['folder']}/{r['name']}: {r['problem']}" for r in rows if r["problem"]]
scored = [r for r in rows if not r["problem"]]
if not scored:
    print(*left_out, sep="\n")
    sys.exit("채점한 사진이 한 장도 없습니다.")
correct = sum(r["right"] for r in scored)
# 소수 첫째 자리 아래는 버립니다. 한 장이라도 틀리면 100.0% 로 보이지 않습니다.
print(f"\n정답률 {correct * 1000 // len(scored) / 10}% ({len(scored)}장 중 {correct}장 맞힘)\n")

table = count_table(scored, labels)
widths = [max(pad(line[i]) for line in table) for i in range(len(table[0]))]
for line in table:
    print("  ".join(pad(cell, width) for cell, width in zip(line, widths)).rstrip())


def show_list(title, chosen):
    print(f"\n{title}: {len(chosen)}장" if chosen else f"\n{title}: 없음")
    for r in sorted(chosen, key=lambda r: r["sure"]):
        print(f"  {r['folder']}/{r['name']}  정답 {r['answer']}, 모델 답 {r['guess']} ({r['sure'] * 100:.2f}%){r['tie']}")


show_list("틀린 사진", [r for r in scored if not r["right"]])
show_list(f"확신이 {LOW:.0%}보다 낮은 사진", [r for r in scored if r["sure"] < LOW])
if left_out:
    print("\n세지 않은 것", *left_out, sep="\n  ")

notes = ["모델을 학습시킬 때 쓴 사진으로 시험하면 정답률이 실제보다 높게 나오기 쉽습니다. 처음 보는 사진으로 시험해 보세요."]
if len(sys.argv) == 1:
    notes.append("이 저장소의 사과사진, 오렌지사진이 학습에 쓰였는지는 알 수 없습니다.")
print("", *notes, sep="\n")

# 4. 결과 폴더에 저장합니다.
now = datetime.now()
out_dir = base_dir / "결과"
try:
    out_dir.mkdir(exist_ok=True)
    csv_path = out_dir / f"채점_{now:%Y-%m-%d_%H%M%S}.csv"
    html_path = csv_path.with_suffix(".html")
    save_csv(csv_path, rows, labels)
    save_html(html_path, scored, labels, left_out, notes, now)
except OSError as e:
    sys.exit(f"결과를 저장하지 못했습니다: {nfc(out_dir)}\n이 폴더에 쓸 수 있는지, 디스크가 가득 차지 않았는지 확인해 주세요. ({e})")
print(f"\n저장했습니다.\n  표(엑셀): {nfc(csv_path)}\n  보고서(웹 브라우저): {nfc(html_path)}")
