"""exe를 만들기 전에, 스누피가 쓰지 않는 부품 파일을 빼서 exe를 가볍게 합니다.
(exe 하나짜리는 켤 때마다 안의 파일을 임시 폴더에 풀기 때문에, 파일이 적을수록 빨리 켜져요)
- 구글 API 설명서 612개(약 114MB) 중 스누피가 쓰는 Gmail·캘린더 2개만 남김
GitHub Actions에서만 실행돼요. 내 PC의 파이썬에는 손대지 않아요.
※ GitHub의 Windows 빌드 컴퓨터는 한국어를 출력하다 멈출 수 있어서, 화면 출력은 영어로만 해요."""
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import googleapiclient

KEEP = {"gmail.v1.json", "calendar.v3.json"}
docs = os.path.join(os.path.dirname(googleapiclient.__file__), "discovery_cache", "documents")
removed = 0
for name in os.listdir(docs):
    if name.endswith(".json") and name not in KEEP:
        os.remove(os.path.join(docs, name))
        removed += 1
left = sorted(os.listdir(docs))
print(f"Removed {removed} unused Google API documents. Kept: {left}")
if not KEEP <= set(left):
    sys.exit("ERROR: gmail.v1.json or calendar.v3.json is missing")
