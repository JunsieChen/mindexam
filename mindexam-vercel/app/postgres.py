"""PostgreSQL connection with the row access conventions used by the service."""
import psycopg
from psycopg.rows import dict_row


class Row(dict):
    def __getitem__(self, key):
        if isinstance(key, int):
            return tuple(self.values())[key]
        return super().__getitem__(key)


def row_factory(cursor):
    make_row = dict_row(cursor)
    return lambda values: Row(make_row(values))


class Connection(psycopg.Connection):
    def execute(self, query, params=None):
        # Match SQLite's serialized write transactions, including validate-then-insert.
        if query == 'begin immediate':
            return super().execute('select pg_advisory_xact_lock(187665)')
        return super().execute(query.replace('?', '%s'), params)

    def executescript(self, ddl):
        self.execute('begin immediate')
        self.execute(ddl.replace('id INTEGER PRIMARY KEY','id SERIAL PRIMARY KEY')
                        .replace('body BLOB','body BYTEA'))


def connect(url):
    return Connection.connect(url, row_factory=row_factory, prepare_threshold=None)
