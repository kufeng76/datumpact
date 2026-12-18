"""Common MySQL wire protocol and metadata validation."""
from dpr.contracts import check
from .base import remaining


def metadata(rows, width, text_columns):
    check(isinstance(rows, (list, tuple)) and rows and all(
        isinstance(row, (list, tuple)) and len(row) >= width
        and all(isinstance(row[i], str) for i in text_columns) for row in rows
    ), "lab", "invalid metadata")
    return rows


def single_row(rows, width):
    check(isinstance(rows, (list, tuple)) and len(rows) == 1
          and isinstance(rows[0], (list, tuple)) and len(rows[0]) == width,
          "lab", "unexpected response shape")
    return rows[0]


class Session:
    """Use the remaining request budget for every PyMySQL socket operation."""

    def command(self, sql, args, deadline):
        self.db._read_timeout = self.db._write_timeout = remaining(deadline)
        with self.db.cursor() as c:
            c.execute(sql, args or None)
            return [col[0] for col in c.description or ()], c.fetchall()
