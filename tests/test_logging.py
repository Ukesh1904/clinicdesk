import json
import logging

from config.middleware import JSONFormatter, RequestIDFilter, request_id_var


def test_request_id_filter_uses_dash_outside_request():
    record = logging.LogRecord(
        name="clinicdesk.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Test message",
        args=(),
        exc_info=None,
    )

    request_id_var.set("-")

    request_id_filter = RequestIDFilter()
    result = request_id_filter.filter(record)

    assert result is True
    assert record.request_id == "-"


def test_json_formatter_includes_required_fields():
    record = logging.LogRecord(
        name="clinicdesk.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Request processed",
        args=(),
        exc_info=None,
    )
    record.request_id = "test-request-123"

    formatter = JSONFormatter()
    formatted = formatter.format(record)
    log_data = json.loads(formatted)

    assert log_data["level"] == "INFO"
    assert log_data["logger"] == "clinicdesk.test"
    assert log_data["request_id"] == "test-request-123"
    assert log_data["message"] == "Request processed"
    assert "time" in log_data


def test_json_formatter_outputs_one_line():
    record = logging.LogRecord(
        name="clinicdesk.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Request processed",
        args=(),
        exc_info=None,
    )
    record.request_id = "-"

    formatter = JSONFormatter()
    formatted = formatter.format(record)

    assert "\n" not in formatted
