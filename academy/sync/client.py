"""Minimal Supabase PostgREST client calls used by the Phase 5 sync worker.

The deployed Phase 3 contract differs from the future architecture sketch:
``public.ingest_activity_events(p_events jsonb)`` accepts only the event keys
built here and returns one status object per event.  Programmes are ordinary
owner-scoped ``public.programmes`` rows managed through PostgREST, and
visibility is set through ``public.set_programme_visibility``.  The server
(RPC/RLS) remains the authority for every write.
"""

from __future__ import annotations

import json
from typing import Any, Mapping, Sequence

from ..auth_client import (
    AuthApiError,
    AuthProtocolError,
    SupabaseAuthClient,
)

PROGRAMME_COLUMNS = "id,owner_id,client_key,title,total_days,total_activities"
CONNECTION_COLUMNS = (
    "id,user_a,user_b,user_a_consented_at,user_b_consented_at,"
    "revoked_at,created_at"
)
EVENT_SUMMARY_KEYS = frozenset(
    {
        "title",
        "week",
        "day",
        "project_id",
        "milestone_id",
        "quiz_id",
        "attempt_ref",
        "score",
        "max_score",
        "passed",
        "percentage",
        "content_version",
        "scoring_version",
    }
)
INGEST_STATUSES = frozenset(
    {
        "accepted",
        "duplicate",
        "conflict",
        "invalid",
        "not_owner",
        "not_shared",
    }
)


class SyncClientError(RuntimeError):
    """Base error for sync-specific protocol/permission failures."""

    code = "sync_client_error"


class SyncPermissionError(SyncClientError):
    """Server did not confirm an active connection/visibility permission."""

    code = "not_shared"

    def __init__(self, message: str | None = None) -> None:
        super().__init__(
            message
            or "No active shared learning connection is available for this "
            "programme. Events stay on this device until sharing is restored."
        )


def build_event_envelope(row: Mapping[str, Any]) -> dict[str, Any]:
    """Build the exact allowlisted ingest payload for one local outbox row."""
    summary_raw = row["summary_json"]
    if isinstance(summary_raw, str):
        try:
            summary = json.loads(summary_raw)
        except Exception as exc:
            raise AuthProtocolError() from exc
    elif isinstance(summary_raw, dict):
        summary = dict(summary_raw)
    else:
        raise AuthProtocolError()
    if not isinstance(summary, dict) or not set(summary) <= EVENT_SUMMARY_KEYS:
        raise AuthProtocolError()
    envelope: dict[str, Any] = {
        "id": str(row["id"]),
        "programme_id": str(row["cloud_programme_id"]),
        "event_type": str(row["event_type"]),
        "activity_ref": str(row["activity_ref"]),
        "activity_type": str(row["activity_type"]),
        "revision": int(row["revision"]),
        "estimated_minutes": int(row["estimated_minutes"]),
        "occurred_at": str(row["occurred_at"]),
        "summary": summary,
    }
    attempt_ref = row["attempt_ref"]
    if attempt_ref is not None:
        envelope["attempt_ref"] = str(attempt_ref)
    return envelope


class SyncApiClient:
    """Small validated wrapper around the Supabase PostgREST client."""

    def __init__(self, auth_client: SupabaseAuthClient) -> None:
        self.auth_client = auth_client

    # ----------------------------------------------------------- connections
    def list_active_connections(
        self, access_token: str, user_id: str
    ) -> list[dict[str, str]]:
        data = self.auth_client.api_request(
            access_token,
            "GET",
            "/rest/v1/learning_connections",
            params={
                "select": CONNECTION_COLUMNS,
                "or": f"(user_a.eq.{user_id},user_b.eq.{user_id})",
                "revoked_at": "is.null",
                "user_a_consented_at": "not.is.null",
                "user_b_consented_at": "not.is.null",
                "order": "created_at.asc,id.asc",
            },
        )
        if data is None:
            return []
        if not isinstance(data, list):
            raise AuthProtocolError()
        active: list[dict[str, str]] = []
        for row in data:
            if not isinstance(row, dict):
                raise AuthProtocolError()
            connection_id = row.get("id")
            user_a = row.get("user_a")
            user_b = row.get("user_b")
            if (
                not isinstance(connection_id, str)
                or not connection_id
                or not isinstance(user_a, str)
                or not isinstance(user_b, str)
                or user_a == user_b
                or user_id not in {user_a, user_b}
            ):
                raise AuthProtocolError()
            if (
                row.get("revoked_at") is not None
                or row.get("user_a_consented_at") is None
                or row.get("user_b_consented_at") is None
            ):
                # Incomplete consent/revoked rows are never treated as active.
                continue
            active.append(
                {
                    "id": connection_id,
                    "partner_user_id": user_b if user_a == user_id else user_a,
                }
            )
        return active

    # ------------------------------------------------------------- programmes
    @staticmethod
    def _normalise_programme(row: Any, *, owner_id: str) -> dict[str, Any]:
        if not isinstance(row, dict):
            raise AuthProtocolError()
        programme_id = row.get("id")
        returned_owner = row.get("owner_id")
        client_key = row.get("client_key")
        title = row.get("title")
        total_days = row.get("total_days")
        total_activities = row.get("total_activities")
        if (
            not isinstance(programme_id, str)
            or not programme_id
            or returned_owner != owner_id
            or not isinstance(client_key, str)
            or not client_key
            or not isinstance(title, str)
            or not title
            or (
                total_days is not None
                and (
                    isinstance(total_days, bool)
                    or not isinstance(total_days, int)
                    or total_days <= 0
                )
            )
            or isinstance(total_activities, bool)
            or not isinstance(total_activities, int)
            or total_activities < 0
        ):
            raise AuthProtocolError()
        return {
            "id": programme_id,
            "owner_id": returned_owner,
            "client_key": client_key,
            "title": title,
            "total_days": total_days,
            "total_activities": total_activities,
        }

    def _list_programmes(
        self, access_token: str, user_id: str, **filters: str
    ) -> list[dict[str, Any]]:
        params = {
            "select": PROGRAMME_COLUMNS,
            "owner_id": f"eq.{user_id}",
        }
        params.update(filters)
        data = self.auth_client.api_request(
            access_token,
            "GET",
            "/rest/v1/programmes",
            params=params,
        )
        if data is None:
            return []
        if not isinstance(data, list):
            raise AuthProtocolError()
        return [
            self._normalise_programme(row, owner_id=user_id) for row in data
        ]

    def ensure_cloud_programme(
        self,
        access_token: str,
        user_id: str,
        *,
        cloud_programme_id: str,
        local_programme_id: str,
        title: str,
        total_days: int | None,
        total_activities: int,
    ) -> str:
        """Find or create one owner-scoped cloud programme row."""
        title_value = (
            title.strip()[:120]
            if isinstance(title, str) and title.strip()
            else str(local_programme_id)[:120]
        )
        total_days_value = (
            int(total_days)
            if isinstance(total_days, int)
            and not isinstance(total_days, bool)
            and total_days > 0
            else None
        )
        total_activities_value = (
            int(total_activities)
            if isinstance(total_activities, int)
            and not isinstance(total_activities, bool)
            and total_activities >= 0
            else 0
        )

        existing: dict[str, Any] | None = None
        by_id = self._list_programmes(
            access_token, user_id, id=f"eq.{cloud_programme_id}"
        )
        if by_id:
            existing = by_id[0]
        else:
            by_key = self._list_programmes(
                access_token, user_id, client_key=f"eq.{local_programme_id}"
            )
            if by_key:
                existing = by_key[0]

        if existing is not None:
            return self._update_programme_metadata(
                access_token,
                user_id,
                existing,
                title=title_value,
                total_days=total_days_value,
                total_activities=total_activities_value,
            )

        body = {
            "id": cloud_programme_id,
            "client_key": local_programme_id,
            "title": title_value,
            "total_days": total_days_value,
            "total_activities": total_activities_value,
        }
        try:
            data = self.auth_client.api_request(
                access_token,
                "POST",
                "/rest/v1/programmes",
                json_body=body,
                prefer="return=representation",
            )
        except AuthApiError as exc:
            # A concurrent creator/retry may win the unique constraint; re-read
            # the owner-scoped row instead of creating a duplicate.
            if exc.status_code == 409 or exc.api_code == "23505":
                found = self._list_programmes(
                    access_token, user_id, id=f"eq.{cloud_programme_id}"
                )
                if not found:
                    found = self._list_programmes(
                        access_token,
                        user_id,
                        client_key=f"eq.{local_programme_id}",
                    )
                if found:
                    return found[0]["id"]
            raise
        if isinstance(data, dict):
            data = [data]
        if not isinstance(data, list) or len(data) != 1:
            raise AuthProtocolError()
        created = self._normalise_programme(data[0], owner_id=user_id)
        if created["client_key"] != local_programme_id:
            raise AuthProtocolError()
        return created["id"]

    def _update_programme_metadata(
        self,
        access_token: str,
        user_id: str,
        existing: dict[str, Any],
        *,
        title: str,
        total_days: int | None,
        total_activities: int,
    ) -> str:
        fields: dict[str, Any] = {}
        if existing["title"] != title:
            fields["title"] = title
        if existing["total_days"] != total_days:
            fields["total_days"] = total_days
        if existing["total_activities"] != total_activities:
            fields["total_activities"] = total_activities
        if not fields:
            return existing["id"]
        data = self.auth_client.api_request(
            access_token,
            "PATCH",
            "/rest/v1/programmes",
            params={
                "id": f"eq.{existing['id']}",
                "owner_id": f"eq.{user_id}",
            },
            json_body=fields,
            prefer="return=representation",
        )
        if isinstance(data, dict):
            data = [data]
        if not isinstance(data, list) or len(data) != 1:
            raise AuthProtocolError()
        updated = self._normalise_programme(data[0], owner_id=user_id)
        if updated["id"] != existing["id"]:
            raise AuthProtocolError()
        return updated["id"]

    def get_shared_dashboard(
        self,
        access_token: str,
        *,
        connection_id: str | None = None,
    ) -> dict[str, Any]:
        body = {"p_connection_id": connection_id} if connection_id is not None else {}
        data = self.auth_client.api_request(
            access_token,
            "POST",
            "/rest/v1/rpc/get_shared_dashboard",
            json_body=body,
        )
        if not isinstance(data, dict):
            raise AuthProtocolError()
        required = {"connection", "learners", "programmes", "timeline", "generated_at"}
        if not required <= set(data):
            raise AuthProtocolError()
        if not isinstance(data["learners"], list):
            raise AuthProtocolError()
        if not isinstance(data["programmes"], list):
            raise AuthProtocolError()
        if not isinstance(data["timeline"], list):
            raise AuthProtocolError()
        return data

    def request_connection(self, access_token: str, partner_user_id: str) -> str:
        data = self.auth_client.api_request(
            access_token,
            "POST",
            "/rest/v1/rpc/request_connection",
            json_body={"p_partner_user_id": partner_user_id},
        )
        if not isinstance(data, str) or not data:
            raise AuthProtocolError()
        return data

    def respond_connection(self, access_token: str, connection_id: str, accept: bool) -> None:
        self.auth_client.api_request(
            access_token,
            "POST",
            "/rest/v1/rpc/respond_connection",
            json_body={"p_connection_id": connection_id, "p_accept": bool(accept)},
        )

    def revoke_connection(self, access_token: str, connection_id: str) -> None:
        self.auth_client.api_request(
            access_token,
            "POST",
            "/rest/v1/rpc/revoke_connection",
            json_body={"p_connection_id": connection_id},
        )

    def set_programme_visibility(
        self,
        access_token: str,
        *,
        programme_id: str,
        connection_id: str,
        shared: bool,
    ) -> None:
        try:
            self.auth_client.api_request(
                access_token,
                "POST",
                "/rest/v1/rpc/set_programme_visibility",
                json_body={
                    "p_programme_id": programme_id,
                    "p_connection_id": connection_id,
                    "p_shared": bool(shared),
                },
            )
        except AuthApiError as exc:
            if exc.api_code == "PGRST202":
                raise
            if exc.status_code in {400, 403, 404, 409, 422}:
                raise SyncPermissionError() from exc
            raise

    # ------------------------------------------------------------------ ingest
    def ingest_activity_events(
        self, access_token: str, events: Sequence[Mapping[str, Any]]
    ) -> list[dict[str, str]]:
        payload = {"p_events": [dict(event) for event in events]}
        data = self.auth_client.api_request(
            access_token,
            "POST",
            "/rest/v1/rpc/ingest_activity_events",
            json_body=payload,
        )
        if not isinstance(data, list):
            raise AuthProtocolError()
        results: list[dict[str, str]] = []
        for item in data:
            if not isinstance(item, dict):
                raise AuthProtocolError()
            event_id = item.get("id")
            status = item.get("status")
            if (
                not isinstance(event_id, str)
                or not event_id
                or not isinstance(status, str)
                or status not in INGEST_STATUSES
            ):
                raise AuthProtocolError()
            results.append({"id": event_id, "status": status})
        return results
