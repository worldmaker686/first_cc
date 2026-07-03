import json
import os
import smtplib
from datetime import datetime, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


def _build_html_body(papers: list[dict], site_title: str) -> str:
    """Build HTML email body from papers."""
    items = []
    for p in papers:
        links = p.get("links", {})
        abs_url = links.get("abs", p.get("url", ""))
        pdf_url = links.get("pdf", "")
        code_url = links.get("code", "")
        title = p.get("title", "")
        authors = ", ".join(p.get("authors", []))
        published = p.get("published", "")[:10]
        summary_en = p.get("summary_en", "")
        summary_zh = p.get("summary_zh", "")
        summary = summary_zh or summary_en or p.get("summary", "")

        item = f"""
        <div style="margin-bottom:24px;border-bottom:1px solid #eee;padding-bottom:16px;">
          <h3 style="margin:0 0 6px;font-size:16px;"><a href="{abs_url}">{title}</a></h3>
          <p style="margin:4px 0;color:#555;font-size:13px;">{authors} | {published}</p>
          <p style="margin:6px 0;font-size:13px;line-height:1.5;color:#333;">{summary}</p>
          <p style="margin:4px 0;font-size:12px;">
            <a href="{abs_url}">Abs</a>
            {" | <a href=\"" + pdf_url + "\">PDF</a>" if pdf_url else ""}
            {" | <a href=\"" + code_url + "\">Code</a>" if code_url else ""}
          </p>
        </div>
        """
        items.append(item)

    body = f"""<html><body style="font-family:Arial,sans-serif;color:#333;max-width:640px;margin:0 auto;padding:20px;">
    <h2 style="border-bottom:2px solid #0066cc;padding-bottom:8px;">{site_title}</h2>
    <p style="color:#666;font-size:13px;">Generated at {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}</p>
    {''.join(items)}
    </body></html>"""
    return body


def _build_markdown(papers: list[dict]) -> str:
    """Build Markdown attachment from papers."""
    lines = [f"# arXiv Daily Papers\n\nGenerated at {datetime.now(timezone.utc).isoformat()}\n"]
    for p in papers:
        links = p.get("links", {})
        abs_url = links.get("abs", p.get("url", ""))
        pdf_url = links.get("pdf", "")
        code_url = links.get("code", "")
        title = p.get("title", "")
        authors = ", ".join(p.get("authors", []))
        published = p.get("published", "")[:10]
        summary_en = p.get("summary_en", "")
        summary_zh = p.get("summary_zh", "")
        summary = summary_zh or summary_en or p.get("summary", "")

        lines.append(f"## {title}\n")
        lines.append(f"- **Authors:** {authors}")
        lines.append(f"- **Published:** {published}")
        lines.append(f"- **Abs:** {abs_url}")
        if pdf_url:
            lines.append(f"- **PDF:** {pdf_url}")
        if code_url:
            lines.append(f"- **Code:** {code_url}")
        lines.append(f"\n{summary}\n")
    return "\n".join(lines)


def send_email(papers: list[dict], email_config: dict, site_title: str = "arXiv 每日论文") -> bool:
    """Send papers via SMTP email."""
    if not email_config.get("enabled", False):
        print("[Emailer] Email not enabled.")
        return False

    smtp_server = email_config.get("smtp_server", "smtp.qq.com")
    port = email_config.get("port", 465)
    use_tls = email_config.get("use_tls", True)
    username = email_config.get("username", "")
    password = os.environ.get(email_config.get("password_env", "EMAIL_PASSWORD"), "")
    recipients = email_config.get("recipients", [])
    max_items = email_config.get("max_items", 10)
    attach_markdown = email_config.get("attach_markdown", False)

    if not username or not password or not recipients:
        print("[Emailer] Missing email credentials or recipients.")
        return False

    papers = papers[:max_items]
    if not papers:
        print("[Emailer] No papers to send.")
        return False

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"{site_title} - {datetime.now(timezone.utc).strftime('%Y-%m-%d')}"
    msg["From"] = username
    msg["To"] = ", ".join(recipients)

    html_body = _build_html_body(papers, site_title)
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    if attach_markdown:
        md_text = _build_markdown(papers)
        msg.attach(MIMEText(md_text, "plain", "utf-8"))

    try:
        if use_tls and port == 465:
            server = smtplib.SMTP_SSL(smtp_server, port, timeout=30)
        else:
            server = smtplib.SMTP(smtp_server, port, timeout=30)
            if use_tls:
                server.starttls()
        server.login(username, password)
        server.sendmail(username, recipients, msg.as_string())
        server.quit()
        print(f"[Emailer] Sent {len(papers)} papers to {len(recipients)} recipient(s).")
        return True
    except Exception as e:
        print(f"[Emailer] Failed to send email: {e}")
        return False
