"""Private, immutable attachments in the local Windows simulator."""

import ctypes
import json
import secrets
from ctypes import wintypes
from uuid import uuid4

from sqlalchemy import text

from src.settlement import install as install_settlement


class _Blob(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.c_void_p)]


def _protect(data: bytes, entropy: bytes, *, decrypt=False) -> bytes:
    """Use user-scoped Windows DPAPI without a UI or a plaintext fallback."""
    crypt = ctypes.WinDLL("crypt32.dll", use_last_error=True)
    release = ctypes.WinDLL("kernel32.dll").LocalFree
    release.argtypes = [ctypes.c_void_p]
    release.restype = ctypes.c_void_p
    operation = crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    pointer = ctypes.POINTER(_Blob)
    operation.argtypes = [
        pointer,
        ctypes.c_void_p,
        pointer,
        ctypes.c_void_p,
        ctypes.c_void_p,
        wintypes.DWORD,
        pointer,
    ]
    operation.restype = wintypes.BOOL
    plain = ctypes.create_string_buffer(data)
    extra = ctypes.create_string_buffer(entropy)
    source = _Blob(len(data), ctypes.addressof(plain))
    context = _Blob(len(entropy), ctypes.addressof(extra))
    output = _Blob()
    try:
        if not operation(
            ctypes.byref(source),
            None,
            ctypes.byref(context),
            None,
            None,
            1,
            ctypes.byref(output),
        ):
            raise ValueError("Private document unavailable")
        return ctypes.string_at(output.data, output.size)
    finally:
        if output.data:
            ctypes.memset(output.data, 0, output.size)
            release(output.data)
        ctypes.memset(source.data, 0, source.size)
        ctypes.memset(context.data, 0, context.size)


def install(db):
    """Prepare a fresh disposable silo after the settlement schema."""
    install_settlement(db)
    with db.begin() as conn:
        conn.exec_driver_sql("""
            CREATE TABLE IF NOT EXISTS private_document (
                seq bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                id text UNIQUE NOT NULL,
                execution_id text NOT NULL,
                lot_id text NOT NULL,
                sender text NOT NULL,
                recipient text NOT NULL,
                request_id text NOT NULL,
                kind text NOT NULL CHECK(kind IN ('invoice','message','proof')),
                version integer NOT NULL CHECK(version>0),
                at_time timestamptz NOT NULL,
                ciphertext bytea NOT NULL,
                FOREIGN KEY(execution_id,lot_id) REFERENCES hold,
                UNIQUE(execution_id,lot_id,sender,kind,request_id),
                UNIQUE(execution_id,lot_id,sender,kind,version)
            );
            CREATE OR REPLACE TRIGGER private_append_only
            BEFORE UPDATE OR DELETE ON private_document
            FOR EACH ROW EXECUTE FUNCTION immutable_record();
        """)


class Vault:
    """Bind all access to a live account and an existing buyer/seller pair."""

    @staticmethod
    def new_key():
        return secrets.token_bytes(32)

    def __init__(self, db, registry, key: bytes):
        if not isinstance(key, bytes) or len(key) != 32:
            raise ValueError("Missing simulation key")
        self.db = db
        self.registry = registry
        self._key = key

    def _entropy(self, row):
        fields = (
            "id",
            "execution_id",
            "lot_id",
            "sender",
            "recipient",
            "kind",
            "request_id",
            "version",
        )
        return self._key + json.dumps([row[k] for k in fields]).encode()

    def _parties(self, conn, token, eid, lot, right="feed"):
        actor = self.registry.account(token, right)
        row = conn.execute(
            text("""
            SELECT buyer,seller FROM hold WHERE execution_id=:e AND lot_id=:l
            AND :a IN (buyer,seller)
        """),
            {"e": eid, "l": lot, "a": actor},
        ).first()
        if not row or (
            actor == row.seller and not self.registry.authorized(token, "sell")
        ):
            raise PermissionError
        return actor, row

    def _store(self, conn, eid, lot, sender, recipient, request_id, kind, data):
        values = {
            "execution_id": eid,
            "lot_id": lot,
            "sender": sender,
            "recipient": recipient,
            "request_id": request_id,
            "kind": kind,
            "id": uuid4().hex,
            "at_time": self.registry.clock(),
        }
        previous = (
            conn.execute(
                text("""
            SELECT * FROM private_document WHERE execution_id=:execution_id AND lot_id=:lot_id
            AND sender=:sender AND kind=:kind AND request_id=:request_id
        """),
                values,
            )
            .mappings()
            .one_or_none()
        )
        if previous:
            if self._decode(previous) != data:
                raise ValueError("Conflicting document request")
            return previous.id
        values["version"] = conn.execute(
            text("""
            SELECT coalesce(max(version),0)+1 FROM private_document WHERE
            execution_id=:execution_id AND lot_id=:lot_id AND sender=:sender AND kind=:kind
        """),
            values,
        ).scalar_one()
        values["ciphertext"] = _protect(data, self._entropy(values))
        conn.execute(
            text("""
            INSERT INTO private_document
            (id,execution_id,lot_id,sender,recipient,request_id,kind,version,at_time,ciphertext)
            VALUES (:id,:execution_id,:lot_id,:sender,:recipient,:request_id,:kind,:version,:at_time,:ciphertext)
        """),
            values,
        )
        return values["id"]

    def deliver(self, token, eid, lot):
        """Materialize one private invoice from an authentic local receipt event."""
        with self.db.begin() as conn:
            conn.exec_driver_sql("SELECT pg_advisory_xact_lock(33001)")
            actor, line = self._parties(conn, token, eid, lot, "invoice")
            if actor != line.buyer:
                raise PermissionError
            row = conn.execute(
                text("""
                SELECT e.event_id,h.goods,h.outbound FROM hold h JOIN settlement_event e
                USING(execution_id,lot_id) WHERE execution_id=:e AND lot_id=:l
                AND e.state='received' AND e.actor=h.buyer
            """),
                {"e": eid, "l": lot},
            ).first()
            if row is None:
                raise ValueError("Receipt required")
            data = json.dumps(
                {
                    "receipt": row.event_id,
                    "lot": lot,
                    "goods": row.goods,
                    "outbound": row.outbound,
                    "total": row.goods + row.outbound,
                    "currency": "TND",
                    "unit": "millime",
                    "simulation": True,
                }
            ).encode()
            return self._store(
                conn, eid, lot, "demo:invoice", actor, row.event_id, "invoice", data
            )

    def send(self, token, eid, lot, request_id, kind, content):
        """Only opaque proof bytes and text messages can be sent by the two parties."""
        data = content.encode() if isinstance(content, str) else content
        if (
            kind not in ("message", "proof")
            or not isinstance(data, bytes)
            or not 1 <= len(data) <= 1000000
        ):
            raise ValueError("Invalid content")
        if (
            not isinstance(request_id, str)
            or not request_id.strip()
            or len(request_id) > 100
        ):
            raise ValueError("Request ID required")
        if kind == "message":
            data.decode("utf-8")
        with self.db.begin() as conn:
            conn.exec_driver_sql("SELECT pg_advisory_xact_lock(33001)")
            actor, line = self._parties(conn, token, eid, lot)
            target = line.buyer if actor == line.seller else line.seller
            return self._store(conn, eid, lot, actor, target, request_id, kind, data)

    def _decode(self, row):
        return _protect(bytes(row.ciphertext), self._entropy(row), decrypt=True)

    def read(self, token, document_id):
        """Return plaintext only to an authorized sender or recipient."""
        with self.db.begin() as conn:
            actor = self.registry.account(token, "feed")
            row = (
                conn.execute(
                    text("""
                SELECT * FROM private_document WHERE id=:id AND :actor IN(sender,recipient)
            """),
                    {"id": document_id, "actor": actor},
                )
                .mappings()
                .one_or_none()
            )
            if row is None:
                raise PermissionError
            self._parties(
                conn,
                token,
                row.execution_id,
                row.lot_id,
                "invoice" if row.kind == "invoice" else "feed",
            )
            return self._decode(row)

    def thread(self, token, eid, lot):
        """List permitted metadata only. Content is fetched separately."""
        with self.db.begin() as conn:
            actor, _ = self._parties(conn, token, eid, lot)
            rows = conn.execute(
                text("""
                SELECT id,kind,version,sender,recipient,at_time AS at FROM private_document
                WHERE execution_id=:e AND lot_id=:l AND :actor IN(sender,recipient)
                ORDER BY seq
            """),
                {"e": eid, "l": lot, "actor": actor},
            ).mappings()
            return [dict(row) for row in rows]
