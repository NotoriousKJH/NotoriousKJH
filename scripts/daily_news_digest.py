import base64
import datetime as dt
import json
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from io import BytesIO
from typing import List, Dict

import feedparser
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload

RSS_URL = os.getenv("NEWS_RSS_URL", "https://news.google.com/rss?hl=ko&gl=KR&ceid=KR:ko")
TOP_N = int(os.getenv("TOP_NEWS_COUNT", "10"))
TIMEZONE = os.getenv("NEWS_TIMEZONE", "Asia/Seoul")
FOLDER_NAME = os.getenv("DRIVE_FOLDER_NAME", "뉴스")


def collect_news() -> List[Dict[str, str]]:
    feed = feedparser.parse(RSS_URL)
    items = []

    for entry in feed.entries[:TOP_N]:
        items.append(
            {
                "title": entry.get("title", "제목 없음"),
                "link": entry.get("link", ""),
                "published": entry.get("published", ""),
                "summary": entry.get("summary", ""),
            }
        )

    if not items:
        raise RuntimeError("뉴스를 가져오지 못했습니다. RSS URL 또는 네트워크 상태를 확인하세요.")

    return items


def build_html_digest(news_items: List[Dict[str, str]], date_str: str) -> str:
    rows = []
    for i, item in enumerate(news_items, start=1):
        rows.append(
            f"""
            <li style=\"margin-bottom:12px;\">
              <strong>{i}. {item['title']}</strong><br/>
              <a href=\"{item['link']}\">기사 보기</a><br/>
              <small>{item['published']}</small>
            </li>
            """
        )

    return f"""
    <html>
      <body>
        <h2>📰 주요 뉴스 TOP {len(news_items)} ({date_str})</h2>
        <ol>
          {''.join(rows)}
        </ol>
      </body>
    </html>
    """


def send_email(html_body: str, news_items: List[Dict[str, str]], date_str: str) -> None:
    sender = os.environ["EMAIL_SENDER"]
    recipient = os.environ["EMAIL_RECIPIENT"]
    smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_username = os.getenv("SMTP_USERNAME", sender)
    smtp_password = os.environ["SMTP_PASSWORD"]

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"[Daily News] 주요뉴스 TOP {len(news_items)} - {date_str}"
    msg["From"] = sender
    msg["To"] = recipient
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    with smtplib.SMTP(smtp_server, smtp_port) as server:
        server.starttls()
        server.login(smtp_username, smtp_password)
        server.sendmail(sender, [recipient], msg.as_string())


def get_drive_service():
    # 기대값: GDRIVE_SERVICE_ACCOUNT_JSON 는 service account JSON 전체 문자열
    raw = os.environ["GDRIVE_SERVICE_ACCOUNT_JSON"]

    # 시크릿이 base64로 저장된 경우도 지원
    if raw.strip().startswith("{"):
        credentials_info = json.loads(raw)
    else:
        decoded = base64.b64decode(raw).decode("utf-8")
        credentials_info = json.loads(decoded)

    creds = service_account.Credentials.from_service_account_info(
        credentials_info,
        scopes=["https://www.googleapis.com/auth/drive.file"],
    )
    return build("drive", "v3", credentials=creds)


def ensure_folder(service, folder_name: str):
    query = (
        f"name='{folder_name}' and mimeType='application/vnd.google-apps.folder' "
        "and trashed=false"
    )
    result = service.files().list(q=query, fields="files(id,name)").execute()
    folders = result.get("files", [])
    if folders:
        return folders[0]["id"]

    metadata = {"name": folder_name, "mimeType": "application/vnd.google-apps.folder"}
    folder = service.files().create(body=metadata, fields="id").execute()
    return folder["id"]


def upload_news_file(service, folder_id: str, news_items: List[Dict[str, str]], date_str: str):
    file_name = f"news-{date_str}.json"
    content = json.dumps(news_items, ensure_ascii=False, indent=2)
    stream = BytesIO(content.encode("utf-8"))

    metadata = {"name": file_name, "parents": [folder_id]}
    media = MediaIoBaseUpload(stream, mimetype="application/json", resumable=False)
    created = service.files().create(body=metadata, media_body=media, fields="id,name").execute()
    return created


def main():
    # tz 데이터 없는 환경 대비해 날짜 표기는 UTC 기준 + 오프셋 문자열만 사용
    now = dt.datetime.utcnow()
    date_str = now.strftime("%Y-%m-%d")

    news_items = collect_news()
    html = build_html_digest(news_items, date_str)

    send_email(html, news_items, date_str)

    drive_service = get_drive_service()
    folder_id = ensure_folder(drive_service, FOLDER_NAME)
    uploaded = upload_news_file(drive_service, folder_id, news_items, date_str)

    print(f"뉴스 {len(news_items)}건 메일 발송 완료")
    print(f"Drive 업로드 완료: {uploaded['name']} ({uploaded['id']})")


if __name__ == "__main__":
    main()
