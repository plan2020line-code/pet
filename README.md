# 데스크톱 펫 설치 안내

화면 아래를 걸어다니는 데스크톱 펫이에요. 누르면 응원해 주고, AI 비서 기능(질문하기, Gmail 요약, 캘린더 알림, 날씨 알림)도 쓸 수 있어요.

> 개인용으로 만든 앱이에요. 저장소는 **Private**로 두세요.
> `credentials.json`, `settings.json`, `google_token*.json` 파일은 **절대 GitHub에 올리지 마세요.** API 키와 로그인 정보가 들어 있어요.

---

## 1. 펫만 쓰기 (AI 없이)

1. `SnoopyPET.exe`를 원하는 폴더(예: `D:\SnoopyPET`)에 넣고 실행하세요.
2. "Windows의 PC 보호" 창이 뜨면 **추가 정보 → 실행**을 누르세요.
3. 처음에 AI 설정 창이 뜨면 **건너뛰기**를 누르세요.

- 처음 실행한 뒤로는 PC를 켤 때 자동으로 실행돼요. 트레이 메뉴에서 끌 수 있어요.
- 숨기기와 종료는 작업표시줄 오른쪽 트레이 아이콘에서 할 수 있어요.
- 이미지와 이름은 펫을 우클릭한 메뉴에서 바꿀 수 있어요.

---

## 2. AI 비서 쓰기: Gemini API 키 (사람마다 각자 발급)

API 키는 **쓰는 사람 본인 계정으로** 받아야 해요. 사용량과 요금이 그 계정으로 잡혀요.

1. https://aistudio.google.com/apikey 에서 본인 Google 계정으로 로그인하세요.
2. **API 키 만들기**를 누른 뒤, 만들어진 키를 복사하세요.
3. 펫 우클릭 → **Gemini API 키 설정**에 붙여 넣고 저장하세요.

키는 내 PC의 `%APPDATA%\SnoopyPET\settings.json`에만 저장돼요.

**실시간 검색:** "물어보기"는 필요할 때 Google 검색으로 최신 정보를 찾아서 대답하고, 답변 카드 아래에 출처 링크를 보여 줘요. 켜고 끄는 곳은 우클릭 → AI 비서 설정 → **실시간 검색 사용**이에요. 기본은 켜짐이에요. Gemini API는 검색 횟수가 매달 일정량까지 무료이고, 그 뒤로는 요금이 붙어요. 메일 요약이나 날씨 같은 자동 기능에는 검색을 쓰지 않아요.

---

## 3. Gmail·캘린더 연동 (선택)

메일 요약과 일정 알림을 쓰려면 **본인 Google 계정으로 "앱 인증 파일(credentials.json)"을 한 번 만들어야 해요.** 다른 사람의 인증 파일은 쓰지 않아요. 아래 순서대로 하면 10분 정도 걸려요. 펫의 **우클릭 → AI 비서 설정 → Google 계정 로그인** 창에도 같은 내용이 바로가기 링크와 함께 나와 있어요.

### 0단계. Google Cloud 프로젝트 만들기
1. https://console.cloud.google.com/projectcreate 에 본인 Gmail로 로그인하세요.
2. 프로젝트 이름(예: `SnoopyPET`)을 입력하고 **만들기**를 누르세요.
3. 화면 위쪽에서 방금 만든 프로젝트가 선택되어 있는지 확인하세요.

### 1단계. Gmail API 켜기
https://console.cloud.google.com/apis/library/gmail.googleapis.com 에서 파란색 **사용** 버튼을 누르세요. "관리"가 보이면 이미 켜진 상태예요.

### 2단계. Google Calendar API 켜기
https://console.cloud.google.com/apis/library/calendar-json.googleapis.com 에서 마찬가지로 **사용** 버튼을 누르세요.

### 3단계. OAuth 동의 화면 설정
https://console.cloud.google.com/auth/overview 에서 **시작하기**를 누르고 아래처럼 입력하세요.
- **앱 이름:** `SnoopyPET`. 이름에 "Gmail", "Google" 같은 단어가 들어가면 오류가 나요.
- **사용자 지원 이메일 / 개발자 연락처:** 본인 Gmail
- **대상:** **외부**

### 4단계. 테스트 사용자 추가 (꼭 해야 해요!)
1. 왼쪽 메뉴에서 **대상(Audience)** 을 누르세요. https://console.cloud.google.com/auth/audience
2. **테스트 사용자 → + Add users**에 **본인 Gmail**을 추가하고 저장하세요.

이걸 빼먹으면 로그인할 때 "액세스 차단됨 (403 access_denied)"이 떠요.

### 5단계. 인증 파일(credentials.json) 받기
1. https://console.cloud.google.com/auth/clients 에서 **클라이언트 만들기**를 누르세요.
2. **애플리케이션 유형:** **데스크톱 앱**, **이름:** `SnoopyPET`을 입력하세요.
3. "AI 기반 에이전트에 이 클라이언트 사용" 체크박스가 보이면 **체크하지 말고** 그대로 두세요.
4. **만들기**를 누른 뒤 **JSON 다운로드**를 눌러 파일을 저장하세요.

### 6단계. 펫에 불러오고 로그인하기
1. 펫 우클릭 → **AI 비서 설정 → Google 계정 로그인** → **credentials.json 불러오기**로 받은 파일을 선택하세요. 설정 반영에 몇 분 걸릴 수 있어요.
2. **Google 계정으로 로그인**을 누르고 본인 Gmail로 로그인하세요.
3. "Google에서 확인하지 않은 앱" 경고가 뜨면 **고급 → SnoopyPET(으)로 이동**을 누르세요. 본인이 만든 앱이라 괜찮아요.
4. Gmail과 캘린더 권한을 체크하고 **계속**을 누르세요.

메일과 일정은 **본인 PC에서만** 읽혀요. 다른 사람에게 전달되지 않아요. 받은 `credentials.json`은 다른 사람에게 주거나 GitHub에 올리지 마세요.

---

## 자주 생기는 문제

| 증상 | 해결 |
|---|---|
| 로그인할 때 **"액세스 차단됨 / 403 access_denied"** | 로그인한 Gmail이 테스트 사용자로 등록되지 않은 거예요. 본인 Google Cloud → 대상 → 테스트 사용자에 그 Gmail을 추가하고(4단계), 몇 분 뒤 다시 로그인하세요. |
| 며칠 뒤 **"Google 로그인이 만료됐어요"** 알림 | 테스트 중인 앱은 Google 정책상 며칠마다 로그인이 풀릴 수 있어요. Google 계정 연동에서 다시 로그인하세요. |
| 로그인은 됐는데 메일·일정 알림이 안 옴 | Google Cloud → API 라이브러리에서 **Gmail API**와 **Google Calendar API**가 둘 다 "사용" 상태인지 확인하세요. |
| exe를 다시 실행해도 안 켜짐 | 펫은 하나만 실행돼요. 트레이에서 종료한 뒤 다시 실행하세요. |
