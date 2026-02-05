"""
Small helper to send a recovery notification email to your support address.
Usage: set SMTP_HOST/SMTP_PORT/SMTP_USER/SMTP_PASS and FROM_EMAIL in your environment, then run:

  python send_recovery_email.py --username vastarastore --error "Instagram blocked login: IP blacklisted" --to support@vastara.online

This script does NOT store secrets and requires valid SMTP credentials to actually send.
"""
import os
import ssl
import smtplib
import argparse
from email.message import EmailMessage
from datetime import datetime


def build_message(from_addr: str, to_addr: str, username: str, error_text: str) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = from_addr
    msg["To"] = to_addr
    msg["Subject"] = f"[Recuperação IG] Conta {username} — problema de login"
    body = (
        f"Olá,\n\n"
        f"Estou com problema para logar na conta Instagram '{username}'. Tela informou:\n\n"
        f"{error_text}\n\n"
        f"Aconteceu em: {datetime.utcnow().isoformat()}Z\n"
        f"IP atual: (por favor, cole aqui o IP ou diga se precisa que eu verifique)\n\n"
        f"Já tentei:\n"
        f" - verificar usuário/senha\n"
        f" - login via celular\n"
        f" - mudar IP (tentar por rede móvel / VPN)\n\n"
        f"Peço ajuda para desbloquear ou para orientação sobre próximos passos.\n\n"
        f"Obrigado.\n"
    )
    msg.set_content(body)
    return msg


def send_email(smtp_host: str, smtp_port: int, smtp_user: str, smtp_pass: str, from_addr: str, to_addr: str, msg: EmailMessage, use_tls: bool = True) -> None:
    context = ssl.create_default_context()
    if use_tls:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
            server.starttls(context=context)
            server.login(smtp_user, smtp_pass)
            server.send_message(msg)
    else:
        with smtplib.SMTP_SSL(smtp_host, smtp_port, context=context, timeout=30) as server:
            server.login(smtp_user, smtp_pass)
            server.send_message(msg)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--username", required=True)
    parser.add_argument("--error", required=True)
    parser.add_argument("--to", default=os.getenv("NOTIFY_TO", "support@vastara.online"))
    args = parser.parse_args()

    smtp_host = os.getenv("SMTP_HOST", "")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "")
    smtp_pass = os.getenv("SMTP_PASS", "")
    from_email = os.getenv("FROM_EMAIL", smtp_user)

    if not smtp_host or not smtp_user or not smtp_pass or not from_email:
        print("SMTP configuration missing. Set SMTP_HOST, SMTP_USER, SMTP_PASS and FROM_EMAIL in your environment.")
        raise SystemExit(1)

    msg = build_message(from_email, args.to, args.username, args.error)
    send_email(smtp_host, smtp_port, smtp_user, smtp_pass, from_email, args.to, msg)
    print(f"Email sent to {args.to} (from {from_email})")
