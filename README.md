# 인공지능 사과와 오렌지 구분하기

[티처블 머신(Teachable Machine)](https://teachablemachine.withgoogle.com/)으로 학습시킨 이미지 모델을
파이썬에서 불러와, 사진 속 과일이 **사과**인지 **오렌지**인지 맞혀 보는 수업 예제입니다.
모델을 직접 짜지 않고, 티처블 머신 웹사이트에서 사진만 올려 학습시킨 모델을 그대로 가져다 씁니다.

- `main37-1.py`: 사진 **한 장**을 분류합니다.
- `main37-2.py`: 폴더 안의 사진을 **모두** 분류하고 마지막에 개수를 셉니다.

`converted_keras/` 의 모델은 티처블 머신의 **모델 내보내기(Export Model) → Tensorflow 탭 → Keras** 로 받은 파일입니다.

## 폴더 구성

```
Apple_Orange_Classifier/
├── main37-1.py            사진 한 장 분류
├── main37-2.py            폴더 안의 사진 모두 분류
├── requirements.txt       필요한 패키지 목록
├── converted_keras/       티처블 머신에서 받은 모델
│   ├── keras_model.h5       학습된 모델
│   └── labels.txt           분류 이름 (0 사과 / 1 오렌지)
├── converted_keras.zip    위 converted_keras 폴더와 같은 내용의 압축 파일(원본 보관용)
├── 검증용사진/            확인용 사진 4장
├── 사과사진/              사과 사진 10장
└── 오렌지사진/            오렌지 사진 10장
```

`converted_keras.zip` 은 `converted_keras/` 폴더와 내용이 똑같은 압축 파일입니다(두 파일 모두 바이트 단위로 같습니다).
프로그램은 압축을 푼 `converted_keras/` 폴더만 사용하므로, 평소에는 압축을 풀 필요가 없습니다.

### converted_keras 폴더의 파일이 없어졌을 때

압축 파일 안에는 폴더 없이 `keras_model.h5` 와 `labels.txt` 두 파일만 들어 있습니다.
그냥 풀면 저장소 맨 위에 파일 두 개가 흩어지므로, 반드시 **`converted_keras/` 폴더 안으로** 풀어야 합니다.
저장소 폴더(`main37-1.py` 가 있는 곳)에서 다음 명령을 실행합니다. `converted_keras/` 폴더는 이미 있으며, 같은 이름의 파일은 덮어씁니다.

```powershell
# Windows PowerShell
Expand-Archive converted_keras.zip -DestinationPath converted_keras -Force
```

```bash
# macOS / Linux
unzip -o converted_keras.zip -d converted_keras
```

푼 뒤 `converted_keras/keras_model.h5` 와 `converted_keras/labels.txt` 가 있으면 됩니다.

## 설치

Python **3.10 ~ 3.13** 에서 동작합니다. (Python 3.12 + TensorFlow 2.22 로 확인했습니다.)
Windows(64비트), Linux, **Apple 칩(M1 이후) Mac** 에서 설치할 수 있습니다.
TensorFlow 는 내려받는 양이 **약 400~600MB** 이고, 설치 후에는 2GB 안팎의 공간을 차지합니다.
인터넷이 빠른 곳에서 설치해 주세요.

### Windows (명령 프롬프트 또는 PowerShell)

```bat
cd Apple_Orange_Classifier
py -3.13 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

`py -3.13` 은 설치된 파이썬 버전에 맞게 `py -3.12` 처럼 바꿔도 됩니다.
PowerShell 에서 `activate` 가 막히면 `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` 를 한 번 실행한 뒤 다시 해 주세요.

### macOS / Linux

> **인텔(Intel) 칩 Mac 은 설치할 수 없습니다.** TensorFlow 2.22 는 인텔 Mac(macOS x86_64)용 설치 파일을 내놓지 않아서
> `pip install` 이 `No matching distribution found for tensorflow==2.22.*` 오류로 멈춥니다.
> (화면 왼쪽 위 사과 모양 메뉴 → 이 Mac에 관하여 에서 "칩: Apple M…" 이면 설치할 수 있고, "프로세서: Intel…" 이면 안 됩니다.)
> 인텔 Mac 에서는 Windows·Linux PC 나 Apple 칩 Mac 을 쓰거나, 웹 브라우저로 [Google Colab](https://colab.research.google.com/) 의
> 새 노트를 열고 셀에 다음을 넣어 실행해 주세요.
>
> ```
> !git clone https://github.com/tigerjk9/Apple_Orange_Classifier
> %cd Apple_Orange_Classifier
> !pip install -r requirements.txt
> !python main37-2.py
> ```

```bash
cd Apple_Orange_Classifier
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 실행

가상환경을 켠 상태에서 실행합니다. 어느 폴더에서 실행해도 프로그램 파일이 있는 폴더를 기준으로 모델과 사진을 찾습니다.

### 사진 한 장 분류 (37-1)

```bash
python main37-1.py
```

```
모델 출력 [사과, 오렌지]: [[0.0000 1.0000]]
O(2).jpg → 오렌지 (100.00%)
```

첫 줄은 모델이 계산한 값(`prediction`) 그대로이며, `labels.txt` 순서대로 사과일 확률과 오렌지일 확률입니다.
둘째 줄은 그중 큰 쪽을 답으로 고른 결과입니다.

다른 사진을 넣어 보려면 사진 경로를 뒤에 붙입니다.

```bash
python main37-1.py "검증용사진/A(1).jpg"
```

### 폴더 안의 사진 모두 분류 (37-2)

```bash
python main37-2.py
```

```
검증용사진 폴더의 사진 4장을 분류합니다. 모델 출력 순서: [사과, 오렌지]
A(1).jpg [0.9999 0.0001] → 사과 (99.99%)
A(2).jpg [0.9970 0.0030] → 사과 (99.70%)
O(1).jpg [0.0002 0.9998] → 오렌지 (99.98%)
O(2).jpg [0.0000 1.0000] → 오렌지 (100.00%)
결과: 사과 2장, 오렌지 2장
```

다른 폴더를 분류하려면 폴더 경로를 뒤에 붙입니다.

```bash
python main37-2.py 사과사진
python main37-2.py 오렌지사진
```

폴더 안의 `.jpg`, `.jpeg`, `.png` 파일을 (대문자 확장자 포함) 이름 순서대로 읽습니다.
투명 배경 PNG 나 흑백 사진, 16비트 흑백 PNG 도 컬러(RGB)로 바꿔서 분류합니다.

## 왜 tf_keras 가 필요한가요?

티처블 머신이 내보내는 `keras_model.h5` 는 **Keras 2** 형식입니다.
TensorFlow 2.16 부터는 `tensorflow.keras` 가 **Keras 3** 으로 바뀌었는데,
Keras 3 은 이 파일을 열지 못하고 `DepthwiseConv2D` 관련 오류를 냅니다.

그래서 두 프로그램은 TensorFlow 를 불러오기 전에 `TF_USE_LEGACY_KERAS=1` 을 설정해
Keras 2 를 담은 `tf_keras` 패키지를 쓰도록 합니다. `tf_keras` 는 TensorFlow 와
**같은 버전**(예: 둘 다 2.22)으로 설치해야 하며, `requirements.txt` 가 그렇게 맞춰 두었습니다.

## 내 모델과 사진으로 해 보기

1. 티처블 머신에서 **이미지 프로젝트(Image Project) → 표준 이미지 모델(Standard image model)** 을 만들고, 클래스별로 사진을 올려 학습시킵니다.
2. **모델 내보내기(Export Model) → Tensorflow 탭 → Keras** 를 고르고 모델을 내려받습니다.
3. 받은 `converted_keras.zip` 을 풀어 나온 `keras_model.h5`, `labels.txt` 로 이 저장소의 `converted_keras/` 안 파일을 바꿉니다.
4. 분류할 사진을 폴더에 넣고 `python main37-2.py 내사진폴더` 로 실행합니다.

클래스가 3개 이상이어도 그대로 동작합니다. 확률이 가장 큰 클래스를 답으로 고릅니다.

## 문제 해결

| 이런 메시지가 나오면 | 이렇게 해 보세요 |
| --- | --- |
| `필요한 패키지(tensorflow)가 설치되어 있지 않습니다.` | 가상환경을 켰는지 확인하고 `pip install -r requirements.txt` 를 실행합니다. `(PIL)` 이면 pillow 가 빠진 것입니다. |
| `tf_keras 패키지가 없어서 티처블 머신 모델(Keras 2 형식)을 열 수 없습니다.` | 안내에 나온 `pip install "tf_keras==2.22.*"` 처럼 TensorFlow 와 같은 버전의 tf_keras 를 설치합니다. |
| `패키지를 불러오는 중 오류가 났습니다. 설치가 망가졌을 수 있습니다.` | 함께 나온 원래 오류를 확인하고 `pip install --force-reinstall -r requirements.txt` 로 다시 설치합니다. Windows 에서 `DLL load failed` 가 보이면 Microsoft Visual C++ 재배포 가능 패키지(x64, 최신)를 설치합니다. |
| `모델 파일을 찾을 수 없습니다: …/converted_keras/keras_model.h5` | `converted_keras` 폴더에 `keras_model.h5` 와 `labels.txt` 가 있는지 확인합니다. 없으면 위 [converted_keras 폴더의 파일이 없어졌을 때](#converted_keras-폴더의-파일이-없어졌을-때) 처럼 압축 파일을 `converted_keras/` 폴더 **안으로** 풉니다. |
| `모델 파일을 읽을 수 없습니다: …` | 파일이 손상되었거나 다른 형식입니다. 티처블 머신에서 **Tensorflow 탭 → Keras** 로 다시 받습니다. |
| `모델이 구분하는 종류 수(2)와 labels.txt 의 이름 수(3)가 다릅니다.` | `keras_model.h5` 와 `labels.txt` 를 같은 다운로드에서 꺼낸 것으로 맞춥니다. |
| `사진 파일을 찾을 수 없습니다: …` | 경로와 파일 이름(괄호, 띄어쓰기 포함)을 확인합니다. 띄어쓰기가 있으면 경로를 `"따옴표"` 로 감쌉니다. |
| `사진으로 읽을 수 없는 파일입니다: …` | jpg, png 같은 그림 파일인지 확인합니다. 37-2 에서는 이런 파일을 `건너뜀` 으로 표시하고 다음 사진으로 넘어갑니다. |
| `사진 파일이 아니라 폴더입니다: …` | 폴더를 분류하려면 `main37-2.py` 를 씁니다. |
| `사진 폴더를 찾을 수 없습니다: …` | 폴더 이름을 확인합니다. |
| `폴더에 사진(jpg, jpeg, png)이 없습니다: …` | 폴더 안에 사진 파일을 넣습니다. |
| `pip install` 중 `ERROR: No matching distribution found for tensorflow==2.22.*` | Python 버전이 3.10 ~ 3.13 인지 `python --version` 으로 확인합니다. 인텔 Mac 이면 위 설치 안내처럼 Colab 이나 다른 PC 를 씁니다. |
