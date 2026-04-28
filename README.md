# Daily News Mail with GitHub Actions

매일 아침 주요 뉴스 10개를 이메일로 받고, 같은 데이터를 Google Drive `뉴스` 폴더에 JSON 파일로 저장합니다.

## 동작 방식
- GitHub Actions 스케줄(기본: KST 오전 7시)에 실행
- Google News RSS에서 상위 10개 뉴스 수집
- HTML 메일로 발송
- Google Drive에 `news-YYYY-MM-DD.json` 업로드

## 1) GitHub Secrets 설정
Repository Settings → **Secrets and variables** → **Actions** → **New repository secret**

필수 Secrets:
- `EMAIL_SENDER`: 발신 이메일
- `EMAIL_RECIPIENT`: 수신 이메일
- `SMTP_PASSWORD`: SMTP 비밀번호 (예: Gmail 앱 비밀번호)
- `GDRIVE_SERVICE_ACCOUNT_JSON`: Google 서비스 계정 JSON 문자열(또는 base64 인코딩 문자열)

## 2) GitHub Variables 설정(선택)
Repository Settings → **Secrets and variables** → **Actions** → **Variables**

선택 Variables:
- `NEWS_RSS_URL` (기본: Google News 한국어 RSS)
- `TOP_NEWS_COUNT` (기본: 10)
- `SMTP_SERVER` (기본: smtp.gmail.com)
- `SMTP_PORT` (기본: 587)
- `SMTP_USERNAME` (기본: `EMAIL_SENDER`)
- `DRIVE_FOLDER_NAME` (기본: `뉴스`)

## 3) Google Drive 서비스 계정 준비
1. Google Cloud 프로젝트 생성
2. Google Drive API 활성화
3. 서비스 계정 생성 후 JSON 키 발급
4. 개인 Google Drive에서 원하는 위치에 폴더를 만들고(또는 자동 생성),
   해당 폴더를 서비스 계정 이메일에 **편집자** 권한으로 공유
5. JSON 내용을 `GDRIVE_SERVICE_ACCOUNT_JSON` secret으로 저장

> 서비스 계정에 공유하지 않으면 파일 업로드가 실패합니다.

## 4) 실행
- 자동 실행: 매일 KST 07:00 (UTC 22:00)
- 수동 실행: Actions 탭에서 **Daily News Mail & Drive Backup** → **Run workflow**

## 파일 구조
- `.github/workflows/daily-news-mail.yml`: 스케줄 및 실행 워크플로
- `scripts/daily_news_digest.py`: 뉴스 수집/메일 발송/Drive 업로드 로직
- `requirements.txt`: 파이썬 패키지
