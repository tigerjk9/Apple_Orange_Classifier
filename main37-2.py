# 37-2. 인공지능 사과와 오렌지 구분하기 - 폴더 안의 사진 모두 분류
# 37-1 과 같은 모델로, 폴더 안의 jpg/jpeg/png 사진을 한 장씩 분류하고 마지막에 개수를 셉니다.
#
# 실행:  python main37-2.py              -> 검증용사진 폴더를 분류합니다.
#        python main37-2.py 사과사진      -> 원하는 폴더를 분류합니다.
import os
import re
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
    # 패키지 자체가 없을 때(ModuleNotFoundError, 이름에 점이 없음)만 "설치 안 됨" 으로 안내합니다.
    # 그 밖의 ImportError(TensorFlow 설치가 망가졌거나 DLL 을 못 읽는 경우)는 원래 오류를 함께 보여 줍니다.
    if isinstance(e, ModuleNotFoundError) and e.name and "." not in e.name:
        sys.exit(f"필요한 패키지({e.name})가 설치되어 있지 않습니다.\n"
                 "가상환경을 켠 뒤 다음 명령으로 설치해 주세요.\n"
                 "    pip install -r requirements.txt")
    sys.exit(f"패키지를 불러오는 중 오류가 났습니다. 설치가 망가졌을 수 있습니다.\n"
             f"    {type(e).__name__}: {e}\n"
             "가상환경을 켠 뒤 다음 명령으로 다시 설치해 보세요.\n"
             "    pip install --force-reinstall -r requirements.txt\n"
             "Windows 에서 DLL 오류가 나면 'Microsoft Visual C++ 재배포 가능 패키지(x64, 최신)' 를 설치한 뒤 다시 실행해 주세요.")
# tf_keras 가 없으면 TensorFlow 는 오류 없이 Keras 3 를 대신 불러오고, 모델을 읽을 때 알기 어려운 오류가 납니다.
if str(getattr(tensorflow.keras, "__version__", "")).startswith("3"):
    tf_version = ".".join(tensorflow.__version__.split(".")[:2])
    sys.exit("tf_keras 패키지가 없어서 티처블 머신 모델(Keras 2 형식)을 열 수 없습니다.\n"
             "가상환경을 켠 뒤 다음 명령으로 설치해 주세요.\n"
             f'    pip install "tf_keras=={tf_version}.*"')


def open_rgb(path):
    """사진을 열어 색이 3개(RGB)이고 값이 0~255 인 그림으로 바꿉니다."""
    image = Image.open(path)
    # 16비트 흑백 사진은 값이 0~65535 라서 그대로 RGB 로 바꾸면 255 를 넘는 값이 모두 255 가 되어 거의 하얗게 됩니다.
    if image.mode.startswith("I;16"):
        # 범위가 0~65535 로 정해져 있으므로 같은 비율(1/257)로 줄여 원래 밝기를 그대로 지킵니다.
        arr = np.asarray(image, dtype=np.float32) / 257
    elif image.mode in ("I", "F"):
        # 32비트 정수·실수 사진은 범위를 알 수 없어서, 0~255 를 벗어나면 가장 어두운 값~가장 밝은 값을 0~255 로 맞춥니다.
        arr = np.nan_to_num(np.asarray(image, dtype=np.float32))
        lo, hi = float(arr.min()), float(arr.max())
        if lo < 0 or hi > 255:
            arr = (arr - lo) * (255 / (hi - lo)) if hi > lo else np.zeros_like(arr)
        elif image.mode == "F" and hi <= 1:
            arr = arr * 255  # 0~1 로 저장된 실수 사진
    else:
        # 투명 배경 PNG(RGBA)나 흑백(L), 팔레트(P) 사진은 Pillow 가 알아서 RGB 로 바꿉니다.
        return image.convert("RGB")
    return Image.fromarray(np.clip(np.rint(arr), 0, 255).astype(np.uint8)).convert("RGB")


# 경로는 이 파일이 있는 폴더를 기준으로 잡습니다. (어느 폴더에서 실행해도 동작)
base_dir = Path(__file__).resolve().parent
model_path = base_dir / "converted_keras" / "keras_model.h5"
labels_path = base_dir / "converted_keras" / "labels.txt"
img_dir = base_dir / "검증용사진"

if len(sys.argv) > 1:
    img_dir = Path(sys.argv[1])
    # 지금 폴더에 없으면 이 파일이 있는 폴더 기준으로 한 번 더 찾아봅니다.
    if not img_dir.exists() and (base_dir / img_dir).exists():
        img_dir = base_dir / img_dir

for need in (model_path, labels_path):
    if not need.is_file():
        sys.exit(f"모델 파일을 찾을 수 없습니다: {need}\n"
                 "converted_keras 폴더에 keras_model.h5 와 labels.txt 가 있는지 확인해 주세요.")
if img_dir.is_file():
    sys.exit(f"폴더가 아니라 파일입니다: {img_dir}\n"
             "사진 한 장을 분류하려면 main37-1.py 를 실행해 주세요.")
if not img_dir.is_dir():
    sys.exit(f"사진 폴더를 찾을 수 없습니다: {img_dir}")


def natural_key(path):
    # "사과 (2).jpg" 가 "사과 (10).jpg" 보다 먼저 오도록 숫자는 숫자로 비교합니다.
    # isdecimal(): '²', '①' 처럼 숫자 모양이지만 int() 로 바꿀 수 없는 글자는 글자로 둡니다.
    return [int(t) if t.isdecimal() else t.lower() for t in re.split(r"(\d+)", path.name)]


# 확장자는 대소문자를 가리지 않습니다. (.JPG, .Png 도 포함)
img_list = sorted((p for p in img_dir.iterdir()
                   if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png")),
                  key=natural_key)
if not img_list:
    sys.exit(f"폴더에 사진(jpg, jpeg, png)이 없습니다: {img_dir}")

# labels.txt 는 반복문 밖에서 한 번만 읽습니다.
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

# Pillow 10 부터 Image.ANTIALIAS 가 없어져서, 같은 방식인 LANCZOS 를 씁니다.
resample = Image.Resampling.LANCZOS if hasattr(Image, "Resampling") else Image.LANCZOS
np.set_printoptions(precision=4, suppress=True, floatmode="fixed")
counts = {name: 0 for name in labels}
skipped = 0

print(f"{img_dir.name} 폴더의 사진 {len(img_list)}장을 분류합니다. 모델 출력 순서: [{', '.join(labels)}]")
for img_path in img_list:
    try:
        image = open_rgb(img_path)
    except (UnidentifiedImageError, OSError):
        print(f"{img_path.name} → 건너뜀 (사진으로 읽을 수 없는 파일입니다)")
        skipped += 1
        continue
    size = (224, 224)
    image = ImageOps.fit(image, size, resample)

    image_array = np.asarray(image)
    normalized_image_array = (image_array.astype(np.float32) / 127.0) - 1
    data[0] = normalized_image_array

    # verbose=0: 진행 막대 없이 결과만 받습니다.
    prediction = model.predict(data, verbose=0)

    # 확률이 가장 큰 칸이 답입니다. (종류가 2개이면 prediction[0,0] > prediction[0,1] 비교와 같습니다)
    best = int(np.argmax(prediction[0]))
    counts[labels[best]] += 1
    # prediction[0] 에는 labels.txt 순서대로 각 이름일 확률이 들어 있습니다. 예: [0.9999 0.0001]
    print(f"{img_path.name} {prediction[0]} → {labels[best]} ({prediction[0, best] * 100:.2f}%)")

summary = ", ".join(f"{name} {n}장" for name, n in counts.items())
if skipped:
    summary += f", 건너뜀 {skipped}장"
print("결과:", summary)
if skipped == len(img_list):
    sys.exit("분류한 사진이 한 장도 없습니다.")
