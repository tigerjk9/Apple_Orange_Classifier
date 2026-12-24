# 37-2. 인공지능 사과와 오렌지 구분하기 - 폴더 안의 사진 모두 분류
# 37-1 과 같은 모델로, 폴더 안의 사진(jpg, png, webp, bmp, gif)을 모두 분류하고 마지막에 개수를 셉니다.
#
# 실행:  python main37-2.py              -> 검증용사진 폴더를 분류합니다.
#        python main37-2.py 사과사진      -> 원하는 폴더를 분류합니다.
import sys

# 패키지 확인, 사진 열기, 모델 읽기처럼 준비하는 코드는 fruit_tools.py 에 모아 두었습니다.
from fruit_tools import (PhotoError, base_dir, check_model_files, find_path, list_photos, load_model,
                         nfc, open_rgb, read_labels, tie_note)
from PIL import Image, ImageOps
import numpy as np

# 폴더 경로를 뒤에 붙이지 않으면 검증용사진 폴더를 씁니다.
img_dir = find_path(sys.argv[1] if len(sys.argv) > 1 else base_dir / "검증용사진")

check_model_files()
if img_dir.is_file():
    sys.exit(f"폴더가 아니라 파일입니다: {nfc(img_dir)}\n"
             "사진 한 장을 분류하려면 main37-1.py 를 실행해 주세요.")
if not img_dir.is_dir():
    sys.exit(f"사진 폴더를 찾을 수 없습니다: {nfc(img_dir)}")

# left_out: 하위 폴더나 heic 사진처럼 분류하지 않고 남긴 것이 있으면 알려 주는 한 줄입니다.
img_list, left_out = list_photos(img_dir)
if not img_list:
    sys.exit(f"폴더에 사진(jpg, jpeg, png, webp, bmp, gif)이 없습니다: {nfc(img_dir)}\n{left_out}".rstrip())

labels = read_labels()       # labels.txt 의 이름. 예: ["사과", "오렌지"]
model = load_model(labels)   # 티처블 머신에서 받은 모델

size = (224, 224)
# Pillow 10 부터 Image.ANTIALIAS 가 없어져서, 같은 방식인 LANCZOS 를 씁니다.
resample = Image.Resampling.LANCZOS if hasattr(Image, "Resampling") else Image.LANCZOS
# 화면에는 소수 넷째 자리까지 반올림해서 보여 줍니다.
np.set_printoptions(precision=4, suppress=True, floatmode="fixed", linewidth=1000)
counts = {name: 0 for name in labels}
skipped = 0

print(f"{nfc(img_dir.name)} 폴더의 사진 {len(img_list)}장을 분류합니다. 모델 출력 순서: [{', '.join(labels)}]")
# 한 장씩 맞히면 느리고 한꺼번에 읽으면 메모리가 모자랄 수 있어서, 32장씩 묶어 맞힙니다.
for start in range(0, len(img_list), 32):
    batch = img_list[start:start + 32]
    data = np.zeros(shape=(len(batch), 224, 224, 3), dtype=np.float32)
    problems = {}  # 읽지 못한 사진과 그 까닭
    for i, img_path in enumerate(batch):
        try:
            image = open_rgb(img_path)
        except PhotoError as e:
            problems[img_path] = e
            continue
        image = ImageOps.fit(image, size, resample)

        image_array = np.asarray(image)
        normalized_image_array = (image_array.astype(np.float32) / 127.0) - 1
        data[i] = normalized_image_array

    # verbose=0: 진행 막대 없이 결과만 받습니다.
    predictions = model.predict(data, verbose=0)

    for img_path, prediction in zip(batch, predictions):
        name = nfc(img_path.name)
        if img_path in problems:
            print(f"{name} → 건너뜀 ({problems[img_path]})")
            skipped += 1
            continue
        # 확률이 가장 큰 칸이 답입니다. (종류가 2개이면 prediction[0] > prediction[1] 비교와 같습니다)
        best = int(np.argmax(prediction))
        counts[labels[best]] += 1
        # prediction 에는 labels.txt 순서대로 각 이름일 확률이 들어 있습니다. 예: [0.9999 0.0001]
        print(f"{name} {prediction} → {labels[best]} ({prediction[best] * 100:.2f}%)" + tie_note(prediction, labels))

summary = ", ".join(f"{name} {n}장" for name, n in counts.items())
if skipped:
    summary += f", 건너뜀 {skipped}장"
print("결과:", summary)
if left_out:
    print(left_out)
if skipped == len(img_list):
    sys.exit("분류한 사진이 한 장도 없습니다.")
