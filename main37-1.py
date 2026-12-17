# 37-1. 인공지능 사과와 오렌지 구분하기 - 사진 한 장 분류
# 티처블 머신(Teachable Machine)으로 만든 모델로 사진 한 장이 사과인지 오렌지인지 맞혀 봅니다.
#
# 실행:  python main37-1.py              -> 검증용사진/O(2).jpg 를 분류합니다.
#        python main37-1.py 내사진.jpg    -> 원하는 사진을 분류합니다.
import os
import sys
from pathlib import Path

# 티처블 머신이 내보낸 keras_model.h5 는 Keras 2 형식입니다.
# TensorFlow 2.16 부터 기본으로 들어간 Keras 3 로는 이 파일을 열 수 없어서,
# tensorflow 를 불러오기 "전에" Keras 2(tf_keras 패키지)를 쓰라고 알려 줍니다.
os.environ["TF_USE_LEGACY_KERAS"] = "1"
# TensorFlow 가 시작할 때 쏟아내는 안내 로그를 숨깁니다.
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
os.environ.setdefault("TF_ENABLE_ONEDNN_OPTS", "0")

try:
    import tensorflow.keras
    from PIL import Image, ImageOps, UnidentifiedImageError
    import numpy as np
except ImportError as e:
    sys.exit(f"필요한 패키지({e.name or e})가 설치되어 있지 않습니다.\n"
             "가상환경을 켠 뒤 다음 명령으로 설치해 주세요.\n"
             "    pip install -r requirements.txt")
# tf_keras 가 없으면 TensorFlow 는 오류 없이 Keras 3 를 대신 불러오고, 모델을 읽을 때 알기 어려운 오류가 납니다.
if str(getattr(tensorflow.keras, "__version__", "")).startswith("3"):
    tf_version = ".".join(tensorflow.__version__.split(".")[:2])
    sys.exit("tf_keras 패키지가 없어서 티처블 머신 모델(Keras 2 형식)을 열 수 없습니다.\n"
             "가상환경을 켠 뒤 다음 명령으로 설치해 주세요.\n"
             f'    pip install "tf_keras=={tf_version}.*"')

# 경로는 이 파일이 있는 폴더를 기준으로 잡습니다. (어느 폴더에서 실행해도 동작)
base_dir = Path(__file__).resolve().parent
model_path = base_dir / "converted_keras" / "keras_model.h5"
labels_path = base_dir / "converted_keras" / "labels.txt"
image_path = base_dir / "검증용사진" / "O(2).jpg"

if len(sys.argv) > 1:
    image_path = Path(sys.argv[1])
    # 지금 폴더에 없으면 이 파일이 있는 폴더 기준으로 한 번 더 찾아봅니다.
    if not image_path.exists() and (base_dir / image_path).exists():
        image_path = base_dir / image_path

for need in (model_path, labels_path):
    if not need.is_file():
        sys.exit(f"모델 파일을 찾을 수 없습니다: {need}\n"
                 "converted_keras 폴더에 keras_model.h5 와 labels.txt 가 있는지 확인해 주세요.")
if image_path.is_dir():
    sys.exit(f"사진 파일이 아니라 폴더입니다: {image_path}\n"
             "폴더 안의 사진을 모두 분류하려면 main37-2.py 를 실행해 주세요.")
if not image_path.is_file():
    sys.exit(f"사진 파일을 찾을 수 없습니다: {image_path}")

with open(labels_path, 'rt', encoding='UTF8') as f:
    readLines = f.readlines()
# "0 사과 " 같은 줄에서 앞의 번호와 공백을 떼고 이름("사과")만 남깁니다.
labels = [line.split(maxsplit=1)[-1].strip() for line in readLines if line.strip()]

# compile=False: 예측만 할 것이라 학습 설정은 불러오지 않습니다. (경고 메시지도 사라집니다)
try:
    model = tensorflow.keras.models.load_model(model_path, compile=False)
except (OSError, ValueError) as e:
    sys.exit(f"모델 파일을 읽을 수 없습니다: {model_path}\n"
             f"티처블 머신의 모델 내보내기에서 'Tensorflow' 탭의 'Keras' 로 받은 파일인지 확인해 주세요. ({e})")
if model.output_shape[-1] != len(labels):
    sys.exit(f"모델이 구분하는 종류 수({model.output_shape[-1]})와 "
             f"labels.txt 의 이름 수({len(labels)})가 다릅니다.")

data = np.ndarray(shape=(1, 224, 224, 3), dtype=np.float32)

try:
    # convert("RGB"): 투명 배경 PNG(RGBA)나 흑백 사진도 색이 3개(RGB)인 사진으로 맞춥니다.
    image = Image.open(image_path).convert("RGB")
except (UnidentifiedImageError, OSError):
    sys.exit(f"사진으로 읽을 수 없는 파일입니다: {image_path}\n"
             "jpg, png 같은 그림 파일인지 확인해 주세요.")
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
np.set_printoptions(precision=4, suppress=True, floatmode="fixed")
print(f"모델 출력 [{', '.join(labels)}]:", prediction)

# 확률이 가장 큰 칸이 답입니다. (종류가 2개이면 prediction[0,0] > prediction[0,1] 비교와 같습니다)
best = int(np.argmax(prediction[0]))
print(f"{image_path.name} → {labels[best]} ({prediction[0, best] * 100:.2f}%)")
