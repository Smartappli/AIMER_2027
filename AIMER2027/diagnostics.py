from copy import copy
from logging import LogRecord
from traceback import walk_tb

from django.utils.html import format_html
from django.utils.log import AdminEmailHandler
from django.views.debug import ExceptionReporter


class PrivateExceptionReporter(ExceptionReporter):
    """Collect code locations without reading request values or traceback locals."""

    def get_traceback_data(self):
        match = self.request.resolver_match if self.request is not None else None
        return {
            "exception_type": self.exc_type.__name__ if self.exc_type else "Django error",
            "view": match.view_name if match and match.url_name else None,
            "frames": [
                (frame.f_globals.get("__name__", "<unknown>"), frame.f_code.co_name, line)
                for frame, line in walk_tb(self.tb)
            ],
        }

    def get_traceback_text(self):
        data = self.get_traceback_data()
        lines = [data["exception_type"]]
        if data["view"]:
            lines.append(f'View: {data["view"]}')
        for module, function, line in data["frames"]:
            lines.append(f"{module}.{function}, line {line}")
        return "\n".join(lines)

    def get_traceback_html(self):
        return format_html("<pre>{}</pre>", self.get_traceback_text())


class PrivateAdminEmailHandler(AdminEmailHandler):
    def emit(self, record: LogRecord) -> None:
        # Django also formats the original message into the mail subject and body.
        summary = copy(record)
        summary.msg = (
            record.exc_info[0].__name__
            if record.exc_info and record.exc_info[0]
            else "Django error"
        )
        summary.args = ()
        summary.stack_info = None
        super().emit(summary)
