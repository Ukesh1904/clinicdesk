import logging

import pytest
from django.http import HttpResponse
from django.test import RequestFactory

from config.middleware import (
    RequestIDFilter,
    RequestIDMiddleware,
    request_id_var,
)


@pytest.fixture
def request_factory():
    return RequestFactory()


def get_response(request):
    return HttpResponse("OK")


def test_valid_incoming_request_id_is_preserved(request_factory):
    request = request_factory.get(
        "/",
        headers={"X-Request-ID": "valid-request-123"},
    )

    middleware = RequestIDMiddleware(get_response)
    response = middleware(request)

    assert response["X-Request-ID"] == "valid-request-123"


@pytest.mark.parametrize(
    "incoming_id",
    [
        "invalid request id",
        "invalid@id",
        "short",
    ],
)
def test_invalid_incoming_request_id_is_replaced(request_factory, incoming_id):
    request = request_factory.get(
        "/",
        headers={"X-Request-ID": incoming_id},
    )

    middleware = RequestIDMiddleware(get_response)
    response = middleware(request)

    generated_id = response["X-Request-ID"]

    assert generated_id != incoming_id
    assert len(generated_id) == 32
    assert all(character in "0123456789abcdef" for character in generated_id)


def test_request_id_longer_than_64_characters_is_replaced(request_factory):
    incoming_id = "a" * 65
    request = request_factory.get(
        "/",
        headers={"X-Request-ID": incoming_id},
    )

    middleware = RequestIDMiddleware(get_response)
    response = middleware(request)

    assert response["X-Request-ID"] != incoming_id
    assert len(response["X-Request-ID"]) == 32


def test_response_always_contains_request_id(request_factory):
    request = request_factory.get("/")

    middleware = RequestIDMiddleware(get_response)
    response = middleware(request)

    assert "X-Request-ID" in response
    assert len(response["X-Request-ID"]) == 32


def test_request_id_is_added_to_log_record(request_factory, caplog):
    request = request_factory.get(
        "/",
        headers={"X-Request-ID": "logging-request-123"},
    )

    logger = logging.getLogger("clinicdesk.middleware.test")
    caplog.handler.addFilter(RequestIDFilter())

    def logging_response(request):
        logger.info("Request processed")
        return HttpResponse("OK")

    middleware = RequestIDMiddleware(logging_response)

    with caplog.at_level(logging.INFO, logger="clinicdesk.middleware.test"):
        middleware(request)

    matching_records = [
        record for record in caplog.records if record.message == "Request processed"
    ]

    assert len(matching_records) == 1
    assert matching_records[0].request_id == "logging-request-123"


def test_context_variable_resets_after_normal_request(request_factory):
    request = request_factory.get(
        "/",
        headers={"X-Request-ID": "normal-request-123"},
    )

    middleware = RequestIDMiddleware(get_response)
    response = middleware(request)

    assert response["X-Request-ID"] == "normal-request-123"
    assert request_id_var.get() == "-"


def test_context_variable_resets_after_view_exception(request_factory):
    request = request_factory.get(
        "/",
        headers={"X-Request-ID": "exception-request-123"},
    )

    def failing_response(request):
        assert request_id_var.get() == "exception-request-123"
        raise RuntimeError("Test view exception")

    middleware = RequestIDMiddleware(failing_response)

    with pytest.raises(RuntimeError, match="Test view exception"):
        middleware(request)

    assert request_id_var.get() == "-"
