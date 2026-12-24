# main37-3.py 의 채점 결과를 표(CSV)와 보고서(HTML)로 저장하는 코드입니다. 직접 실행하는 파일이 아닙니다.
#
# 보고서의 모습은 과일 선별장입니다. 모델이 답한 이름마다 나무 상자가 하나씩 있고,
# 사진은 모델이 넣은 상자에 확신이 낮은 순서로 담깁니다. 파란색은 '틀림' 한 가지 뜻으로만 씁니다.
import base64
import csv
import io
import unicodedata
from html import escape

LOW = 0.9  # 확신이 이보다 낮으면 '다시 볼 사진' 으로 알려 줍니다.


def pad(text, width=None):
    """한글은 두 칸을 차지합니다. width 를 주면 그 폭에 맞춰 오른쪽을 빈칸으로 채우고, 안 주면 폭을 돌려줍니다."""
    size = sum(0 if unicodedata.combining(c) else 2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)
    return size if width is None else text + " " * (width - size)


def count_table(rows, labels):
    """줄은 정답, 칸은 모델 답인 표를 만듭니다. 시험 사진이 있는 정답만 줄로 넣습니다."""
    table = [["정답＼모델 답", *labels, "맞힌 사진"]]
    for answer in labels:
        mine = [r for r in rows if r["answer"] == answer]
        if mine:
            cells = [str(sum(r["guess"] == label for r in mine)) for label in labels]
            table.append([answer, *cells, f"{len(mine)}장 중 {sum(r['right'] for r in mine)}장"])
    return table


def safe_cell(text):
    """엑셀은 = + - @ 로 시작하는 칸을 계산식으로 실행합니다. 앞에 작은따옴표를 붙여 글자로 두게 합니다."""
    return "'" + text if text.strip()[:1] in ("=", "+", "-", "@") else text


def save_csv(path, rows, labels):
    # utf-8-sig: 엑셀에서 열어도 한글이 깨지지 않습니다.
    with open(path, "w", encoding="utf-8-sig", errors="replace", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["폴더", "파일", "정답", "모델 답", "채점", "확신(%)", *(safe_cell(f"{x} 확률") for x in labels), "참고"])
        for r in rows:
            cells = [safe_cell(r[k]) for k in ("folder", "name", "answer")]
            if r["problem"]:
                writer.writerow([*cells, "", "건너뜀", "", *[""] * len(labels), r["problem"]])
            else:
                writer.writerow([*cells, safe_cell(r["guess"]), "맞음" if r["right"] else "틀림", f"{r['sure'] * 100:.2f}",
                                 *(f"{p:.4f}" for p in r["probs"]), r["tie"].strip(" ()")])


# ---------- HTML 보고서 ----------

CSS = """
@font-face { font-family: SUITE; src: url("../fonts/SUITE-Variable.woff2") format("woff2"); font-weight: 300 900; }
:root { --floor: #dfe4e3; --paper: #fff; --ink: #1d2322; --soft: #48514f; --line: #8b9693;
  --wood: #d7a765; --wood-dark: #a87639; --wood-gap: #6b4519; --stencil: #2b1a08; --wrong: #1b3f9c; }
* { box-sizing: border-box; }
body { margin: 0; background: var(--floor); color: var(--ink); overflow-wrap: anywhere; word-break: keep-all;
  font: 500 16px/1.6 SUITE, "Malgun Gothic", "Apple SD Gothic Neo", "Noto Sans KR", sans-serif; }
main, footer { max-width: 1760px; margin: 0 auto; padding: 0 clamp(16px, 3vw, 48px); }
h1, h2, h3, p, table, figure, ul { margin: 0; padding: 0; }
header { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 24px 64px; padding: clamp(24px, 4vw, 48px) 0 32px; align-items: end; }
header > :first-child { flex: 1 1 min(100%, 520px); }
h1 { font-size: clamp(30px, 4.4vw, 60px); line-height: 1.15; font-weight: 850; letter-spacing: -.03em; }
.rate { font-size: 20px; font-weight: 700; margin: 12px 0; }
header p { max-width: 44em; }
.scroll { overflow-x: auto; max-width: 100%; }
table { border-collapse: collapse; background: var(--paper); font-variant-numeric: tabular-nums; }
caption { text-align: left; font-weight: 700; padding-bottom: 8px; }
th, td { border: 1px solid var(--line); padding: 9px 16px; text-align: right; white-space: nowrap; }
th { font-weight: 700; }
tbody th, thead th:first-child { text-align: left; }
th { min-width: 4em; max-width: 14em; white-space: normal; overflow-wrap: break-word; }
td.right { font-weight: 800; }
td.wrong { color: var(--wrong); font-weight: 800; }
.how { padding: 14px 0 20px; border-top: 2px solid var(--ink); }
.crates { display: grid; gap: 32px; align-items: start; grid-template-columns: repeat(auto-fit, minmax(min(100%, 400px), 1fr)); }
.crate { display: flow-root; padding: 0 20px 20px; border: solid var(--wood-gap); border-width: 0 0 3px; color: var(--stencil);
  background: linear-gradient(var(--wood-dark) 0 0) left / 20px 100% no-repeat, linear-gradient(var(--wood-dark) 0 0) right / 20px 100% no-repeat,
    linear-gradient(var(--wood) 0 0) bottom / 100% 20px no-repeat, var(--wood-gap); }
.board { position: relative; margin: 0 -20px; padding: 14px 40px 16px; background: var(--wood); border-bottom: 5px solid var(--wood-gap); }
.board::before, .board::after { content: ""; position: absolute; top: 18px; bottom: 18px; width: 8px; background:
    radial-gradient(circle 4px, var(--stencil) 96%, transparent) top / 8px 8px no-repeat, radial-gradient(circle 4px, var(--stencil) 96%, transparent) bottom / 8px 8px no-repeat; }
.board::before { left: 14px; } .board::after { right: 14px; }
h2 { font-size: clamp(30px, 3vw, 44px); line-height: 1.2; font-weight: 900; letter-spacing: .02em; }
.board p { font-weight: 700; }
h3, .empty { background: var(--wood); padding: 5px 14px; font-size: 16px; font-weight: 700; margin-top: 14px; }
.photos { display: grid; gap: 14px; padding: 14px; list-style: none; align-items: start; grid-template-columns: repeat(auto-fill, minmax(118px, 1fr)); }
.photos img { display: block; width: 100%; height: auto; aspect-ratio: 1; background: var(--paper); }
.photos figcaption { background: var(--paper); color: var(--ink); padding: 6px 8px 8px; font-size: 14px; line-height: 1.4; word-break: break-all; }
.photos b { display: block; font-size: 16px; font-variant-numeric: tabular-nums; word-break: keep-all; }
.tag { display: block; background: var(--wrong); color: #fff; padding: 6px 8px 6px 28px; font-weight: 800; font-size: 15px; line-height: 1.35;
  position: relative; word-break: keep-all; overflow-wrap: anywhere; }
.tag::before { content: ""; position: absolute; left: 10px; top: 12px; width: 9px; height: 9px; border-radius: 50%; background: var(--paper); }
.miss { border: 4px solid var(--wrong); outline: 3px solid var(--paper); }
.left { padding: 28px 0 0; } .left h2 { font-size: 20px; letter-spacing: 0; } .left ul { padding-left: 20px; }
footer { padding-top: 40px; padding-bottom: 32px; font-size: 14px; color: var(--soft); }
footer a { color: inherit; display: inline-block; padding: 12px 4px; }
a:focus-visible, .scroll:focus-visible { outline: 3px solid var(--ink); outline-offset: 2px; }
@media (max-width: 480px) { th, td { padding: 8px 9px; font-size: 15px; } .rate { font-size: 18px; } .board { padding: 12px 32px; } }
@media print {
  @page { margin: 14mm; }
  body { background: none; font-size: 11pt; } main, footer { padding: 0; max-width: none; }
  .crates { display: block; } .crate { background: none; border: 2px solid var(--ink); padding: 0; margin-bottom: 8mm; }
  .board { background: none; margin: 0; border-bottom: 2px solid var(--ink); } .board::before, .board::after { display: none; }
  h3, .empty { background: none; } .board, h2, h3 { break-after: avoid; } .board, .photos li, .left { break-inside: avoid; }
  .scroll { overflow: visible; } th, td { padding: 1mm 1.5mm; font-size: 9pt; min-width: 0; white-space: normal; } td { white-space: nowrap; } tr { break-inside: avoid; }
  .photos { display: block; padding: 3mm; } .photos li { display: inline-block; vertical-align: top; width: 15%; margin: 0 1% 4mm 0; } .photos figcaption { background: none; padding: 1mm 0; font-size: 9pt; }
  .tag { background: none; color: var(--wrong); border: 2px solid var(--wrong); padding: 1mm; } .tag::before { display: none; }
}
"""


def thumbnail(image):
    """사진을 작게 줄여 HTML 안에 넣을 수 있는 글자로 바꿉니다."""
    jpg = io.BytesIO()
    image.resize((176, 176)).save(jpg, "JPEG", quality=80)
    return "data:image/jpeg;base64," + base64.b64encode(jpg.getvalue()).decode()


def photo_html(r):
    result = "맞음" if r["right"] else f"틀림. 정답은 {r['answer']}"
    alt = f"{r['folder']}의 {r['name']}. 모델 답 {r['guess']}, 확신 {r['sure'] * 100:.2f}%. {result}"
    tag = "" if r["right"] else f'<span class="tag">정답은 {escape(r["answer"])}</span>'
    return (f'<li><figure{"" if r["right"] else " class=miss"}><img src="{r["thumbnail"]}" width="176" height="176" alt="{escape(alt)}">'
            f'{tag}<figcaption><b>{r["sure"] * 100:.2f}%{" 비김" if r["tie"] else ""}</b>{escape(r["name"])}</figcaption></figure></li>')


def crate_html(label, rows):
    mine = sorted((r for r in rows if r["guess"] == label), key=lambda r: r["sure"])
    wrong = sum(not r["right"] for r in mine)
    parts = [f'<section class="crate"><div class="board"><h2>{escape(label)}</h2>',
             f'<p>{len(mine)}장 담음, 잘못 담은 사진 {wrong}장</p></div>']
    if not mine:
        parts.append('<p class="empty">모델이 이 이름으로 답한 사진이 없습니다.</p>')
    for title, group in ((f"확신 {LOW:.0%} 미만", [r for r in mine if r["sure"] < LOW]),
                         (f"확신 {LOW:.0%} 이상", [r for r in mine if r["sure"] >= LOW])):
        if group:
            parts += [f'<h3>{title} {len(group)}장</h3><ul class="photos">', *map(photo_html, group), "</ul>"]
    return "\n".join([*parts, "</section>"])


def table_html(rows, labels):
    head, *lines = count_table(rows, labels)
    out = ["<table><caption>정답(줄)과 모델 답(칸)</caption><thead><tr>",
           *(f'<th scope="col">{escape(cell)}</th>' for cell in head), "</tr></thead><tbody>"]
    for answer, *cells, total in lines:
        out.append(f'<tr><th scope="row">{escape(answer)}</th>')
        for label, n in zip(labels, cells):
            kind = "right" if label == answer else "wrong" if n != "0" else ""
            out.append(f'<td class="{kind}">{n}{" 틀림" if kind == "wrong" else ""}</td>')
        out.append(f"<td>{total}</td></tr>")
    return "".join([*out, "</tbody></table>"])


def save_html(path, rows, labels, left_out, notes, now):
    """사진까지 담은 HTML 파일 하나를 만듭니다. 사진은 모델이 본 모습(가운데를 정사각형으로 자른 것) 그대로입니다."""
    correct = sum(r["right"] for r in rows)
    left = "".join(f"<li>{escape(line)}</li>" for line in left_out)
    page = f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>정답률 시험 결과: {len(rows)}장 중 {correct}장 맞힘</title><style>{CSS}</style></head><body><main>
<header><div><h1>{len(rows)}장 중 {correct}장을 맞혔습니다</h1>
<p class="rate">정답률 {correct * 1000 // len(rows) / 10}%, {now:%Y년 %m월 %d일 %H:%M} 시험</p>
<p>{escape(" ".join(notes))}</p></div>
<div class="scroll" tabindex="0" role="region" aria-label="정답과 모델 답 표">{table_html(rows, labels)}</div></header>
<p class="how">상자에는 모델이 답한 이름이 적혀 있습니다. 사진은 확신이 낮은 것부터 담았고, 모델이 본 대로 가운데를 정사각형으로 잘랐습니다. 잘못 담은 사진에는 파란 꼬리표로 정답을 붙였습니다.</p>
<div class="crates">{"".join(crate_html(label, rows) for label in labels)}</div>
{f'<section class="left"><h2>세지 않은 것</h2><ul>{left}</ul></section>' if left else ""}
</main><footer>만든 사람: 닷커넥터(김진관). 질문 중심 수업과 학습과학을 연구합니다.
<a href="https://tigerjk9.github.io/">블로그</a> <a href="https://tigerjk9.github.io/about/">소개</a></footer></body></html>
"""
    path.write_text(page, encoding="utf-8", errors="replace")
