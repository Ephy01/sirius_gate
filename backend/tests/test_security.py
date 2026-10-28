import base64
import hashlib
import hmac
import json
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.security import InvalidTokenError, decode_bearer_token, issue_bearer_token


def signed_token(payload: object, settings: Settings) -> str:
    header = {'alg': 'HS256', 'typ': 'JWT'}
    segments = []
    for value in (header, payload):
        encoded = base64.urlsafe_b64encode(json.dumps(value).encode()).rstrip(b'=')
        segments.append(encoded.decode('ascii'))
    signing_input = '.'.join(segments)
    signature = hmac.new(
        settings.security_secret.encode(), signing_input.encode('ascii'), hashlib.sha256
    ).digest()
    encoded_signature = base64.urlsafe_b64encode(signature).rstrip(b'=').decode('ascii')
    return f'{signing_input}.{encoded_signature}'


def test_issued_token_can_be_decoded() -> None:
    settings = Settings(_env_file=None)
    token, expires_at = issue_bearer_token(settings=settings, role='organizer', subject='organizer')

    claims = decode_bearer_token(token, settings)

    assert claims['role'] == 'organizer'
    assert claims['sub'] == 'organizer'
    assert claims['exp'] == int(expires_at.timestamp())


@pytest.mark.parametrize('token', ['', 'a.b', 'a.b.c.d', 'é.payload.signature', 'a.b.é', 'a.b.!'])
def test_malformed_token_is_rejected(token: str) -> None:
    with pytest.raises(InvalidTokenError):
        decode_bearer_token(token, Settings(_env_file=None))


@pytest.mark.parametrize('payload', [None, [], ['organizer'], 'organizer', 1])
def test_signed_payload_must_be_an_object(payload: object) -> None:
    settings = Settings(_env_file=None)

    with pytest.raises(InvalidTokenError):
        decode_bearer_token(signed_token(payload, settings), settings)


@pytest.mark.parametrize('role', [[], {}, 1, None, 'administrator'])
def test_signed_role_must_be_a_known_string(role: object) -> None:
    settings = Settings(_env_file=None)
    claims = {'role': role, 'sub': 'organizer', 'exp': int(datetime.now(UTC).timestamp()) + 60}

    with pytest.raises(InvalidTokenError):
        decode_bearer_token(signed_token(claims, settings), settings)


def test_token_signature_rejects_inserted_characters() -> None:
    settings = Settings(_env_file=None)
    token, _ = issue_bearer_token(settings=settings, role='organizer', subject='organizer')
    header, payload, signature = token.split('.')
    altered = f'{header}.{payload}.!{signature}'

    with pytest.raises(InvalidTokenError):
        decode_bearer_token(altered, settings)


def test_expired_token_is_rejected() -> None:
    settings = Settings(_env_file=None)
    token, _ = issue_bearer_token(
        settings=settings,
        role='organizer',
        subject='organizer',
        not_after=datetime.now(UTC) - timedelta(seconds=1),
    )

    with pytest.raises(InvalidTokenError, match='expired'):
        decode_bearer_token(token, settings)


def test_unicode_access_code_is_rejected_without_server_error(tmp_path) -> None:
    settings = Settings(_env_file=None, database_url=f'sqlite:///{tmp_path / "access.db"}')
    with TestClient(create_app(settings)) as client:
        response = client.post('/api/v1/access/redeem', json={'code': 'НЕВЕРНЫЙ-КОД'})

    assert response.status_code == 401
    assert response.json()['detail']['code'] == 'INVALID_ACCESS_CODE'


@pytest.mark.parametrize('code', ['\ud800xx', 'private-code-' * 10])
def test_validation_errors_do_not_echo_access_codes(tmp_path, code: str) -> None:
    settings = Settings(_env_file=None, database_url=f'sqlite:///{tmp_path / "validation.db"}')
    with TestClient(create_app(settings)) as client:
        response = client.post(
            '/api/v1/access/redeem',
            content=json.dumps({'code': code}),
            headers={'Content-Type': 'application/json'},
        )

    assert response.status_code == 422
    error = response.json()['detail'][0]
    assert error['loc'] == ['body', 'code']
    assert error['type'] in {'string_unicode', 'string_too_long'}
    assert 'msg' in error
    assert 'input' not in error
    assert 'ctx' not in error
    assert code not in response.text


def test_malformed_bearer_token_returns_unauthorized(tmp_path) -> None:
    settings = Settings(_env_file=None, database_url=f'sqlite:///{tmp_path / "token.db"}')
    with TestClient(create_app(settings)) as client:
        response = client.get('/api/v1/contests', headers={'Authorization': 'Bearer a.b.!'})

    assert response.status_code == 401
    assert response.json()['detail']['code'] == 'INVALID_TOKEN'
