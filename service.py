from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store
import os
from pathlib import Path
from jinja2 import Template, Environment, FileSystemLoader, select_autoescape
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import os
from pathlib import Path
from jinja2 import Template, Environment, FileSystemLoader, select_autoescape
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_user_id(
    request: Request,
    db: Session,
    user_id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.user_id == user_id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_platform_auth_package_mayson_auth_otp_email_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthOtpEmailLogin,
):
    email: str = raw_data.email

    login_status: str = "Login initiated"

    random_otp = random.randint(int(100000), int(999999))

    random_string = str(random_otp)

    email_body = "dear_user_code" + " " + random_string + " " + "end_user_code"

    msg = MIMEMultipart()
    msg["From"] = "abhigyan.pal@backstract.io"
    msg["To"] = raw_data.email
    msg["Subject"] = "Mayson User Registeration"
    jinja_env = Environment(
        loader=FileSystemLoader("templates"),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = jinja_env.get_template("otp.html")
    body = template.render(otp=random_string)
    msg.attach(MIMEText(body, "html"))
    server = smtplib.SMTP(
        os.getenv("key_bb896b5e8e464a0686a98df56b6281a3"),
        os.getenv("key_4354e0b942cf403899e22b26442fd6d1"),
    )
    server.starttls()
    server.login(
        os.getenv("key_7f6c28ff3cf242de958da17d63921aae"),
        os.getenv("key_612378c7be1e43cd9a35f348ed39c78e"),
    )
    server.sendmail("abhigyan.pal@backstract.io", raw_data.email, msg.as_string())
    server.quit()

    record_to_be_added = {"otp": random_otp, "email": email}
    new_mayson_platform_auth_otp = models.MaysonPlatformAuthOtp(**record_to_be_added)
    db.add(new_mayson_platform_auth_otp)
    db.commit()
    db.refresh(new_mayson_platform_auth_otp)
    post_user_otp = new_mayson_platform_auth_otp.to_dict()

    gen_pass: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    generated_pass = md5_crypt.hash(gen_pass)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))
    has_a_record_already = query.count() > 0

    if has_a_record_already:
        pass

    else:

        record_to_be_added = {"email": email, "password": generated_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user = new_users.to_dict()

    login_status = "OTP sent to email. Please verify login by going to /verify"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"login_status": login_status},
    }
    return res


async def post_platform_auth_package_mayson_auth_otp_email_verify(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthOtpEmailVerify,
):
    email: str = raw_data.email
    otp: str = raw_data.otp

    query = db.query(models.MaysonPlatformAuthOtp)
    query = query.filter(and_(models.MaysonPlatformAuthOtp.email == email))
    has_record = query.count() > 0

    if not has_record:

        raise HTTPException(status_code=404, detail="Email not found.")
    else:
        pass

    query = db.query(models.MaysonPlatformAuthOtp)
    query = query.filter(and_(models.MaysonPlatformAuthOtp.email == email))

    query = query.order_by(models.MaysonPlatformAuthOtp.created_at.desc())

    query = query.limit(1)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    # update latest user

    try:
        latest_user = users_all[0] or {}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    # http exception if otp not match

    try:
        if latest_user["otp"] != otp:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Unauthorized. OTP Verification failed for user.",
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_otp = query.first()

    user_otp = (
        (user_otp.to_dict() if hasattr(user_otp, "to_dict") else vars(user_otp))
        if user_otp
        else user_otp
    )

    # convert date/time to strings

    try:
        for key, value in latest_user.items():
            if isinstance(value, (datetime, date, time)):
                latest_user[key] = value.isoformat()
            else:
                latest_user[key] = value
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt
    from datetime import timezone

    secret_key = """dfkjhdgkjhflkjhdflsdkjhgkfjx,gk"""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 604800),
        "data": latest_user,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    res = {"status": 200, "message": "Login successful", "data": {"jwt": generated_jwt}}
    return res


async def get_platform_auth_package_mayson_auth_magic_verify(
    request: Request,
    db: Session,
    token: str,
):

    # hash incoming magic link token

    try:
        import hashlib
        from datetime import datetime

        # param_obj = dict(request.query_params)
        # token = param_obj.get("token")
        param_obj = token

        if not token:
            raise HTTPException(status_code=400, detail="Magic link token is required.")

        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        now = datetime.utcnow()
        login_status = "Login initiated"
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.MaysonPlatformAuthMagicLink)
    query = query.filter(
        and_(models.MaysonPlatformAuthMagicLink.token_hash == token_hash)
    )
    has_magic_link = query.count() > 0

    if not has_magic_link:

        raise HTTPException(status_code=401, detail="Invalid magic link.")
    else:
        pass

    query = db.query(models.MaysonPlatformAuthMagicLink)
    query = query.filter(
        and_(models.MaysonPlatformAuthMagicLink.token_hash == token_hash)
    )

    query = query.order_by(models.MaysonPlatformAuthMagicLink.created_at.desc())

    query = query.limit(1)

    magic_links = query.all()
    magic_links = (
        [new_data.to_dict() for new_data in magic_links] if magic_links else magic_links
    )

    # validate magic link

    try:
        # Added time, timedelta to gracefully handle ORM pure time returns
        from datetime import datetime, time, timedelta

        latest_magic_link = magic_links[0] if magic_links else {}
        if not latest_magic_link:
            raise HTTPException(status_code=401, detail="Invalid magic link.")

        is_used_value = latest_magic_link.get("is_used")
        if is_used_value is True or str(is_used_value).lower() == "true":
            raise HTTPException(
                status_code=401, detail="Magic link has already been used."
            )

        expires_at_value = latest_magic_link.get("expires_at")
        if isinstance(expires_at_value, str):
            expires_at_value = datetime.fromisoformat(
                expires_at_value.replace("Z", "+00:00")
            ).replace(tzinfo=None)

        # Standardize pure datetime.time issues to safely check against `.now()` operations
        if isinstance(expires_at_value, time):
            created_at_value = latest_magic_link.get("created_at")
            if isinstance(created_at_value, str):
                created_at_value = datetime.fromisoformat(
                    created_at_value.replace("Z", "+00:00")
                ).replace(tzinfo=None)

            # Form standard valid datetime combining prior recorded date + newly evaluated time
            if isinstance(created_at_value, datetime):
                expires_at_value = datetime.combine(
                    created_at_value.date(), expires_at_value
                )
                # In the rare situation of magic-link creation pushing midnight limit boundaries
                if expires_at_value < created_at_value:
                    expires_at_value += timedelta(days=1)
            else:
                expires_at_value = datetime.combine(now.date(), expires_at_value)

        # Standard check can now function flawlessly
        if expires_at_value and expires_at_value < now:
            raise HTTPException(status_code=401, detail="Magic link has expired.")

        user_identity = latest_magic_link.get("email")
        if not user_identity:
            raise HTTPException(
                status_code=401, detail="Magic link user identity is missing."
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    # convert date/time to strings

    try:
        from datetime import date, datetime, time

        for key, value in user_record.items():
            if isinstance(value, (datetime, date, time)):
                user_record[key] = value.isoformat()
            else:
                user_record[key] = value
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt
    from datetime import timezone

    secret_key = """dfkjhdgkjhflkjhdflsdkjhgkfjx,gk"""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 604800),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    query = db.query(models.MaysonPlatformAuthMagicLink)
    query = query.filter(
        and_(models.MaysonPlatformAuthMagicLink.token_hash == token_hash)
    )
    updated_magic_link = query.first()

    if updated_magic_link:
        for key, value in {"is_used": True}.items():
            setattr(updated_magic_link, key, value)

        db.commit()

        db.refresh(updated_magic_link)

        updated_magic_link = (
            updated_magic_link.to_dict()
            if hasattr(updated_magic_link, "to_dict")
            else vars(updated_magic_link)
        )

    # set web app exists flag

    try:
        web_app_exists = False
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    # redirect to web app if it exists
    if web_app_exists:

        # redirect to deployed web app

        try:
            login_status = "Login successful"
            final_url = (
                f"/auth/callback?token={generated_jwt}&login_status={login_status}"
            )
            return RedirectResponse(url=final_url)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(500, str(e))

    else:
        pass

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def post_platform_auth_package_mayson_auth_magic_email_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthMagicEmailLogin,
):
    email: str = raw_data.email

    # generate magic link token

    try:
        import hashlib
        import secrets
        from datetime import datetime, timedelta

        login_status = "Login initiated"
        magic_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(magic_token.encode("utf-8")).hexdigest()
        created_at = datetime.utcnow()
        expires_at = created_at + timedelta(minutes=15)
        deployed_api_url = "https://cc1fbde45ead-in-south-01.mayson.dev/us-west-1-backstractelb-f2e57b-coll-48f5db49d24b4ea6bc795177ae73486f".rstrip(
            "/"
        ) or str(
            request.base_url
        ).rstrip(
            "/"
        )
        magic_link = f"{deployed_api_url}/api/platform_auth_package/mayson/auth/magic/verify?token={magic_token}"
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    msg = MIMEMultipart()
    msg["From"] = "abhigyan.pal@backstract.io"
    msg["To"] = raw_data.email
    msg["Subject"] = "Mayson Magic Link Login"
    jinja_env = Environment(
        loader=FileSystemLoader("templates"),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = jinja_env.get_template("magic_link.html")
    body = template.render(magic_link=magic_link)
    msg.attach(MIMEText(body, "html"))
    server = smtplib.SMTP(
        os.getenv("key_bb896b5e8e464a0686a98df56b6281a3"),
        os.getenv("key_4354e0b942cf403899e22b26442fd6d1"),
    )
    server.starttls()
    server.login(
        os.getenv("key_7f6c28ff3cf242de958da17d63921aae"),
        os.getenv("key_612378c7be1e43cd9a35f348ed39c78e"),
    )
    server.sendmail("abhigyan.pal@backstract.io", raw_data.email, msg.as_string())
    server.quit()

    record_to_be_added = {
        "email": email,
        "is_used": False,
        "created_at": created_at,
        "expires_at": expires_at,
        "token_hash": token_hash,
    }
    new_mayson_platform_auth_magic_link = models.MaysonPlatformAuthMagicLink(
        **record_to_be_added
    )
    db.add(new_mayson_platform_auth_magic_link)
    db.commit()
    db.refresh(new_mayson_platform_auth_magic_link)
    post_magic_link = new_mayson_platform_auth_magic_link.to_dict()

    gen_pass: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    generated_pass = md5_crypt.hash(gen_pass)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))
    has_a_record_already = query.count() > 0

    if has_a_record_already:
        pass

    else:

        record_to_be_added = {"email": email, "password": generated_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user = new_users.to_dict()

    login_status = "Magic link sent. Please check your email."

    res = {
        "status": 200,
        "message": "Magic link sent",
        "data": {"login_status": login_status},
    }
    return res
