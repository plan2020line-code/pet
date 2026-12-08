"""exe를 만들기 전에, 스누피가 쓰지 않는 부품 파일을 빼서 exe를 가볍게 합니다.
(exe 하나짜리는 켤 때마다 안의 파일을 임시 폴더에 풀기 때문에, 파일이 적을수록 빨리 켜져요)
- 구글 API 설명서 612개(약 114MB) 중 스누피가 쓰는 Gmail·캘린더 2개만 남김
GitHub Actions에서만 실행돼요. 내 PC의 파이썬에는 손대지 않아요."""
import os
import googleapiclient

KEEP = {"gmail.v1.json", "calendar.v3.json"}
docs = os.path.join(os.path.dirname(googleapiclient.__file__), "discovery_cache", "documents")
removed = 0
for name in os.listdir(docs):
    if name.endswith(".json") and name not in KEEP:
        os.remove(os.path.join(docs, name))
        removed += 1
left = sorted(os.listdir(docs))
print(f"구글 API 설명서 {removed}개 뺌, 남은 것: {left}")
assert KEEP <= set(left), "Gmail·캘린더 설명서가 없어요"
