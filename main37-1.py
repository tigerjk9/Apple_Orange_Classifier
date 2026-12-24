# 37-1. 인공지능 사과와 오렌지 구분하기 - 사진 한 장 분류
# 티처블 머신(Teachable Machine)으로 만든 모델로 사진 한 장이 사과인지 오렌지인지 맞혀 봅니다.
#
# 실행:  python main37-1.py              -> 검증용사진/O(2).jpg 를 분류합니다.
#        python main37-1.py 내사진.jpg    -> 원하는 사진을 분류합니다.
import sys

# 패키지 확인, 사진 열기, 모델 읽기처럼 준비하는 코드는 fruit_tools.py 에 모아 두었습니다.
from fruit_tools import (PhotoError, base_dir, check_model_files, find_path, load_model,
                         nfc, open_rgb, read_labels, tie_note)
from PIL import Image, ImageOps
import numpy as np

# 사진 경로를 뒤에 붙이지 않으면 검증용사진 폴더의 오렌지 사진을 씁니다.
image_path = find_path(sys.argv[1] if len(sys.argv) > 1 else base_dir / "검증용사진" / "O(2).jpg")

check_model_files()
if image_path.is_dir():
    sys.exit(f"사진 파일이 아니라 폴더입니다: {nfc(image_path)}\n"
             "폴더 안의 사진을 모두 분류하려면 main37-2.py 를 실행해 주세요.")
if not image_path.is_file():
    sys.exit(f"사진 파일을 찾을 수 없습니다: {nfc(image_path)}")

labels = read_labels()       # labels.txt 의 이름. 예: ["사과", "오렌지"]
model = load_model(labels)   # 티처블 머신에서 받은 모델

data = np.ndarray(shape=(1, 224, 224, 3), dtype=np.float32)

try:
    image = open_rgb(image_path)
except PhotoError as e:
    sys.exit(f"{e}: {nfc(image_path)}\n{e.hint}")
size = (224, 224)
# Pillow 10 부터 Image.ANTIALIAS 가 없어져서, 같은 방식인 LANCZOS 를 씁니다.
resample = Image.Resampling.LANCZOS if hasattr(Image, "Resampling") else Image.LANCZOS
image = ImageOps.fit(image, size, resample)

image_array = np.asarray(image)
normalized_image_array = (image_array.astype(np.float32) / 127.0) - 1
data[0] = normalized_image_array

# verbose=0: 진행 막대 없이 결과만 받습니다.
prediction = model.predict(data, verbose=0)
# prediction 에는 labels.txt 순서대로 각 이름일 확률이 들어 있습니다. 예: [[0.0001 0.9999]]
# 화면에는 소수 넷째 자리까지 반올림해서 보여 줍니다.
np.set_printoptions(precision=4, suppress=True, floatmode="fixed", linewidth=1000)
print(f"모델 출력 [{', '.join(labels)}]:", prediction)

# 확률이 가장 큰 칸이 답입니다. (종류가 2개이면 prediction[0,0] > prediction[0,1] 비교와 같습니다)
best = int(np.argmax(prediction[0]))
print(f"{nfc(image_path.name)} → {labels[best]} ({prediction[0, best] * 100:.2f}%)" + tie_note(prediction[0], labels))
