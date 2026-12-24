# 37장 프로그램들이 함께 쓰는 준비 코드입니다. 직접 실행하는 파일이 아닙니다.
# 사진 찾기·열기, labels.txt 와 모델 읽기, 한국어 안내가 들어 있습니다.
# 사과와 오렌지를 맞히는 과정은 main37-1.py 와 main37-2.py 에 있습니다.
import codecs
import os
import re
import sys
import unicodedata
import warnings
from pathlib import Path

# 티처블 머신이 내보낸 keras_model.h5 는 Keras 2 형식입니다.
# TensorFlow 2.16 부터 기본으로 들어간 Keras 3 로는 이 파일을 열 수 없어서,
# tensorflow 를 불러오기 "전에" Keras 2(tf_keras 패키지)를 쓰라고 알려 줍니다.
os.environ["TF_USE_LEGACY_KERAS"] = "1"
# TensorFlow 가 시작할 때 쏟아내는 안내 로그를 숨깁니다.
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
os.environ.setdefault("TF_ENABLE_ONEDNN_OPTS", "0")

# 불러올 때 쓰는 이름과 pip 로 설치할 때 쓰는 이름이 다른 패키지입니다.
PIP_NAMES = {"PIL": "pillow", "absl": "absl-py", "google": "protobuf"}


def explain_import_error(e):
    """패키지를 불러오지 못한 까닭을 한국어로 알려 주는 글을 만듭니다."""
    # 패키지 자체가 없을 때(ModuleNotFoundError, 이름에 점이 없음)만 "설치 안 됨" 으로 안내합니다.
    # 그 밖의 ImportError(TensorFlow 설치가 망가졌거나 DLL 을 못 읽는 경우)는 원래 오류를 함께 보여 줍니다.
    if isinstance(e, ModuleNotFoundError) and e.name and "." not in e.name:
        return (f"필요한 패키지({PIP_NAMES.get(e.name, e.name)})가 설치되어 있지 않습니다.\n"
                "가상환경을 켠 뒤 다음 명령으로 설치해 주세요.\n"
                "    pip install -r requirements.txt")
    return (f"패키지를 불러오는 중 오류가 났습니다. 설치가 망가졌을 수 있습니다.\n"
            f"    {type(e).__name__}: {e}\n"
            "가상환경을 켠 뒤 다음 명령으로 다시 설치해 보세요.\n"
            "    pip install --force-reinstall -r requirements.txt\n"
            "Windows 에서 DLL 오류가 나면 'Microsoft Visual C++ 재배포 가능 패키지(x64, 최신)' 를 설치한 뒤 다시 실행해 주세요.")


try:
    from PIL import Image, ImageOps, UnidentifiedImageError
    import numpy as np
except ImportError as e:
    sys.exit(explain_import_error(e))

# 사진을 열 때 Pillow 가 띄우는 영어 경고가 결과 사이에 섞이지 않게 합니다.
warnings.filterwarnings("ignore", module=r"PIL\.")
# 화면이 나타낼 수 없는 글자를 만나면 멈추지 않고 '?' 로 바꿔 보여 줍니다. (Windows 에서 결과를 파일로 저장할 때 등)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(errors="replace")

# 경로는 이 파일이 있는 폴더를 기준으로 잡습니다. (어느 폴더에서 실행해도 동작)
base_dir = Path(__file__).resolve().parent
model_path = base_dir / "converted_keras" / "keras_model.h5"
labels_path = base_dir / "converted_keras" / "labels.txt"

# 읽는 사진 형식과, 그림이지만 읽지 않는 형식입니다. 읽지 않는 것은 몇 장인지 알려 줍니다.
PHOTO_TYPES = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif")
OTHER_TYPES = (".heic", ".heif", ".avif", ".tif", ".tiff", ".svg", ".jfif", ".jp2", ".raw", ".dng", ".psd")


def nfc(text):
    """맥에서 만든 파일 이름은 'ㅅㅏㄱㅗㅏ' 처럼 풀려 있을 때가 있습니다. '사과' 로 모아 줍니다."""
    return unicodedata.normalize("NFC", str(text))


# ---------- 파일과 폴더 찾기 ----------

def find_path(text):
    """지금 폴더에서 찾고, 없으면 이 파일이 있는 폴더에서 한 번 더 찾습니다. 못 찾으면 받은 경로를 그대로 돌려줍니다."""
    path = Path(text)
    places = (Path(), base_dir)
    for place in places:
        if (place / path).exists():
            return place / path
    # 글자 모양은 같은데 저장된 방식(NFC/NFD)만 다른 이름도 찾아봅니다.
    for place in places:
        found = Path((place / path).anchor)
        for part in (place / path).relative_to(found).parts:
            if not (found / part).exists():
                try:
                    part = next(p.name for p in found.iterdir() if nfc(p.name) == nfc(part))
                except (OSError, StopIteration):
                    break
            found = found / part
        else:
            return found
    return path


def natural_key(path):
    # "사과 (2).jpg" 가 "사과 (10).jpg" 보다 먼저 오도록 숫자는 숫자로 비교합니다.
    # isdecimal(): '²', '①' 처럼 숫자 모양이지만 int() 로 바꿀 수 없는 글자는 글자로 둡니다.
    return [int(t) if t.isdecimal() else t.lower() for t in re.split(r"(\d+)", nfc(path.name))], path.name


def list_folder(folder):
    """폴더 안의 파일 목록과 하위 폴더 목록을 이름 순서로 돌려줍니다. '.' 으로 시작하는 숨은 폴더는 뺍니다."""
    try:
        items = sorted(folder.iterdir(), key=natural_key)
        return [p for p in items if p.is_file()], [p for p in items if p.is_dir() and not p.name.startswith(".")]
    except OSError as e:
        sys.exit(f"폴더를 열 수 없습니다: {nfc(folder)}\n이 폴더를 볼 권한이 있는지 확인해 주세요. ({e.strerror})")


def list_photos(folder):
    """폴더 안의 사진 목록과, 분류하지 않고 남긴 것을 알리는 한 줄(없으면 빈 글)을 돌려줍니다."""
    files, folders = list_folder(folder)
    # 확장자는 대소문자를 가리지 않습니다. (.JPG, .Png 도 포함)
    photos = [p for p in files if p.suffix.lower() in PHOTO_TYPES]
    others = [p.suffix.lower()[1:] for p in files if p.suffix.lower() in OTHER_TYPES]
    left_out = []
    if folders:
        left_out.append(f"하위 폴더 {len(folders)}개")
    if others:
        left_out.append(f"읽지 않는 형식의 그림 {len(others)}장({', '.join(sorted(set(others)))})")
    line = "분류하지 않고 남긴 것: " + ", ".join(left_out) if left_out else ""
    if "heic" in others:
        line += ". heic 는 jpg 로 바꾸면 분류할 수 있습니다."
    return photos, line


# ---------- 사진 열기 ----------

class PhotoError(Exception):
    """사진을 읽을 수 없을 때의 오류입니다. 까닭은 str(e), 해결 방법은 e.hint 에 들어 있습니다."""

    def __init__(self, reason, hint):
        super().__init__(reason)
        self.hint = hint


def is_heic(path):
    """확장자를 jpg 로 바꿔 놓은 아이폰 사진도 있어서, 파일 앞부분까지 봅니다."""
    if path.suffix.lower() in (".heic", ".heif"):
        return True
    try:
        with open(path, "rb") as f:
            head = f.read(12)
    except OSError:
        return False
    return head[4:8] == b"ftyp" and head[8:12] in (b"heic", b"heix", b"hevc", b"mif1", b"msf1")


def open_rgb(path):
    """사진을 열어 색이 3개(RGB)이고 값이 0~255 인 그림으로 바꿉니다."""
    try:
        with Image.open(path) as image:
            image.load()
            return to_rgb(image)
    except (Image.DecompressionBombError, MemoryError):
        # 압축을 풀면 컴퓨터가 멈출 만큼 커지는 파일을 Pillow 가 막아 준 것입니다. 이 제한은 풀지 않습니다.
        raise PhotoError("사진이 너무 큽니다. 크기를 줄여 주세요",
                         "가로×세로가 약 1억 7천만 화소를 넘는 사진은 읽지 않습니다.") from None
    except PermissionError:
        raise PhotoError("열 권한이 없는 파일입니다", "다른 프로그램에서 열려 있으면 닫고, 파일을 읽을 권한이 있는지 확인해 주세요.") from None
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, EOFError):
        if is_heic(path):
            raise PhotoError("아이폰 사진 형식인 heic 는 읽을 수 없습니다", "jpg 로 바꿔 저장한 뒤 다시 실행해 주세요.") from None
        raise PhotoError("사진으로 읽을 수 없는 파일입니다", "jpg, png 같은 그림 파일인지 확인해 주세요.") from None


def to_rgb(image):
    # 옛 Pillow 는 16비트 흑백 PNG 를 "I;16" 이 아니라 "I" 로 엽니다.
    is_16bit = image.mode.startswith("I;16") or (image.mode == "I" and image.format == "PNG")
    # 휴대폰은 사진을 눕혀 저장하고 '이만큼 돌려서 보세요' 라는 쪽지(EXIF)를 붙입니다. 그 쪽지대로 바로 세웁니다.
    try:
        image = ImageOps.exif_transpose(image)
    except Exception:
        pass  # 쪽지가 망가진 사진은 저장된 방향 그대로 씁니다.
    # 16비트 흑백 사진은 값이 0~65535 라서 그대로 RGB 로 바꾸면 255 를 넘는 값이 모두 255 가 되어 거의 하얗게 됩니다.
    if is_16bit:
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
    elif image.mode in ("RGBA", "LA", "PA") or "transparency" in image.info:
        # 투명한 곳에도 눈에 안 보이는 색이 숨어 있어 결과를 바꿀 수 있습니다. 흰 종이 위에 올려놓은 그림으로 바꿉니다.
        image = image.convert("RGBA")
        paper = Image.new("RGB", image.size, "white")
        paper.paste(image, mask=image.getchannel("A"))
        return paper
    else:
        # 흑백(L), 팔레트(P) 사진은 Pillow 가 알아서 RGB 로 바꿉니다.
        return image.convert("RGB")
    return Image.fromarray(np.clip(np.rint(arr), 0, 255).astype(np.uint8)).convert("RGB")


# ---------- labels.txt 와 모델 읽기 ----------

def check_model_files():
    for need in (model_path, labels_path):
        if not need.is_file():
            sys.exit(f"모델 파일을 찾을 수 없습니다: {need}\n"
                     "converted_keras 폴더에 keras_model.h5 와 labels.txt 가 있는지 확인해 주세요.")


def read_labels(path=labels_path):
    """labels.txt 에서 이름만 순서대로 읽습니다."""
    raw = path.read_bytes()
    try:
        text = raw.removeprefix(codecs.BOM_UTF8).decode("utf-8")
    except UnicodeDecodeError:
        try:
            text = raw.decode("cp949")  # 옛 메모장에서 'ANSI' 로 저장한 한글 파일
        except UnicodeDecodeError:
            sys.exit(f"labels.txt 의 글자를 읽을 수 없습니다: {path}\n"
                     "메모장에서 열어 인코딩을 'UTF-8' 로 골라 다시 저장해 주세요.")
    # "0 사과 " 같은 줄에서 앞의 번호와 공백을 떼고 이름("사과")만 남깁니다. 번호가 없는 "빨간 사과" 는 그대로 둡니다.
    labels = [re.sub(r"^[0-9]+\s+", "", nfc(line).strip()) for line in text.splitlines() if line.strip()]
    if not labels:
        sys.exit(f"labels.txt 에 이름이 없습니다: {path}\n"
                 "티처블 머신에서 받은 labels.txt 로 다시 바꿔 넣어 주세요.")
    same = sorted({name for name in labels if labels.count(name) > 1})
    if same:
        sys.exit(f"labels.txt 에 같은 이름이 두 번 이상 있습니다: {', '.join(same)}\n"
                 "결과를 구분할 수 있게 labels.txt 에서 이름을 서로 다르게 고쳐 주세요. (예: 과일 → 과일A, 과일B)")
    return labels


def load_model(labels):
    """모델을 읽고, 구분하는 종류 수가 labels.txt 와 같은지 확인합니다."""
    try:
        import tensorflow.keras
    except ImportError as e:
        sys.exit(explain_import_error(e))
    # tf_keras 가 없으면 TensorFlow 는 오류 없이 Keras 3 를 대신 불러오고, 모델을 읽을 때 알기 어려운 오류가 납니다.
    if str(getattr(tensorflow.keras, "__version__", "")).startswith("3"):
        tf_version = ".".join(tensorflow.__version__.split(".")[:2])
        sys.exit("tf_keras 패키지가 없어서 티처블 머신 모델(Keras 2 형식)을 열 수 없습니다.\n"
                 "가상환경을 켠 뒤 다음 명령으로 설치해 주세요.\n"
                 f'    pip install "tf_keras=={tf_version}.*"')
    # compile=False: 예측만 할 것이라 학습 설정은 불러오지 않습니다. (경고 메시지도 사라집니다)
    try:
        model = tensorflow.keras.models.load_model(model_path, compile=False)
    except (OSError, ValueError) as e:
        sys.exit(f"모델 파일을 읽을 수 없습니다: {model_path}\n"
                 f"티처블 머신의 모델 내보내기에서 'Tensorflow' 탭의 'Keras' 로 받은 파일인지 확인해 주세요. ({e})")
    if model.output_shape[-1] != len(labels):
        sys.exit(f"모델이 구분하는 종류 수({model.output_shape[-1]})와 "
                 f"labels.txt 의 이름 수({len(labels)})가 다릅니다.")
    return model


# ---------- 답 읽기 ----------

def tie_note(probabilities, labels):
    """가장 큰 확률이 둘 이상 같으면(소수 넷째 자리까지) '비김' 이라고 알리는 글을, 아니면 빈 글을 돌려줍니다."""
    rounded = np.round(probabilities, 4)
    tied = [name for name, p in zip(labels, rounded) if p == rounded.max()]
    return f" (비김: {', '.join(tied)})" if len(tied) > 1 else ""


def match_label(folder_name, labels):
    """폴더 이름이 라벨과 같거나 라벨로 시작하면 그 라벨이 정답입니다. 여럿이면 가장 긴 라벨을 고르고, 없으면 None 입니다."""
    name = nfc(folder_name).lower()
    return max((label for label in labels if name.startswith(label.lower())), key=len, default=None)
