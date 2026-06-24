import base64
import hashlib
import os

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.core.exceptions import ValidationError


def _fernet():
    configured_key = os.getenv("JIRA_CREDENTIAL_KEY")
    if configured_key:
        key = configured_key.encode()
    else:
        digest = hashlib.sha256(settings.SECRET_KEY.encode()).digest()
        key = base64.urlsafe_b64encode(digest)
    return Fernet(key)


def encrypt_token(token):
    return _fernet().encrypt(token.encode()).decode()


def decrypt_token(encrypted_token):
    if not encrypted_token:
        return ""
    try:
        return _fernet().decrypt(encrypted_token.encode()).decode()
    except (InvalidToken, ValueError) as exc:
        raise ValidationError("保存的 JIRA Token 无法解密，请重新输入。") from exc


def resolve_credential(config):
    if config.encrypted_api_token:
        if config.credential_auth_method and config.credential_auth_method != config.auth_method:
            raise ValidationError("保存的凭据与当前认证方式不匹配，请重新输入。")
        return decrypt_token(config.encrypted_api_token)
    env_var = config.token_env_var if config.auth_method == config.AuthMethod.TOKEN else config.password_env_var
    return os.getenv(env_var, "")


resolve_token = resolve_credential
