"""Per-list access settings applied to reminders (AccessControlledReminders).

The memory store has three lists: "Reminders" (id inbox, the default),
"Groceries" and "Shared" (read-only at the source).
"""

import pytest

from apple_calendar_mcp.access import AccessPolicy
from apple_calendar_mcp.models import ReminderDraft, ReminderList, ReminderPatch
from apple_calendar_mcp.reminders import AccessControlledReminders, MemoryReminderStore
from apple_calendar_mcp.store import NotFoundError, ReadOnlyCalendarError

from .conftest import IST


@pytest.fixture
def inner() -> MemoryReminderStore:
    store = MemoryReminderStore(IST)
    store.create_reminder(ReminderDraft(title="Call the bank"))
    store.create_reminder(ReminderDraft(title="Oat milk", list_id="groceries"))
    return store


def guarded(inner: MemoryReminderStore, **policy: str) -> AccessControlledReminders:
    return AccessControlledReminders(inner, AccessPolicy.parse(**policy))


def titles(store: AccessControlledReminders, list_ids: list[str] | None = None) -> set[str]:
    return {r.title for r in store.list_reminders(list_ids, completed=False)}


def test_lists_hide_and_mark_read_only(inner: MemoryReminderStore) -> None:
    store = guarded(inner, hidden="Groceries", read_only="Reminders")
    lists = {rl.id: rl for rl in store.list_reminder_lists()}
    assert set(lists) == {"inbox", "shared"}
    assert lists["inbox"].writable is False and lists["inbox"].is_default


def test_hidden_lists_leave_no_trace(inner: MemoryReminderStore) -> None:
    store = guarded(inner, hidden="Groceries")
    assert titles(store) == {"Call the bank"}
    assert titles(store, ["groceries", "inbox"]) == {"Call the bank"}
    milk = next(r for r in inner.list_reminders(["groceries"], completed=False))
    with pytest.raises(NotFoundError):
        store.get_reminder(milk.id)
    with pytest.raises(NotFoundError):
        store.create_reminder(ReminderDraft(title="Bread", list_id="groceries"))


def test_only_list_that_matches_nothing_shows_nothing(inner: MemoryReminderStore) -> None:
    assert titles(guarded(inner, only="Work")) == set()


def test_read_only_default_list_asks_for_another(inner: MemoryReminderStore) -> None:
    store = guarded(inner, read_only="Reminders")
    with pytest.raises(ReadOnlyCalendarError, match="default reminder list is read-only"):
        store.create_reminder(ReminderDraft(title="Pay rent"))
    made = store.create_reminder(ReminderDraft(title="Pay rent", list_id="groceries"))
    assert made.list_id == "groceries"


def test_updates_respect_both_lists(inner: MemoryReminderStore) -> None:
    store = guarded(inner, read_only="Groceries")
    bank = next(r for r in inner.list_reminders(["inbox"], completed=False))
    milk = next(r for r in inner.list_reminders(["groceries"], completed=False))
    with pytest.raises(ReadOnlyCalendarError, match="read-only for this server"):
        store.update_reminder(milk.id, ReminderPatch(title="Soy milk"))
    with pytest.raises(ReadOnlyCalendarError):
        store.update_reminder(bank.id, ReminderPatch(list_id="groceries"))
    renamed = store.update_reminder(bank.id, ReminderPatch(title="Call the bank today"))
    assert renamed.title == "Call the bank today"


def test_delete_needs_a_writable_list(inner: MemoryReminderStore) -> None:
    store = guarded(inner, read_only="Groceries")
    bank = next(r for r in inner.list_reminders(["inbox"], completed=False))
    milk = next(r for r in inner.list_reminders(["groceries"], completed=False))
    with pytest.raises(ReadOnlyCalendarError):
        store.delete_reminder(milk.id)
    assert store.delete_reminder(bank.id).title == "Call the bank"
    assert titles(store) == {"Oat milk"}


def test_no_default_list_needs_a_list_id() -> None:
    store = MemoryReminderStore(IST, lists=[ReminderList(id="a", title="A", writable=True)])
    with pytest.raises(NotFoundError, match="No default reminder list"):
        store.create_reminder(ReminderDraft(title="Anything"))
    assert store.create_reminder(ReminderDraft(title="Anything", list_id="a")).list_id == "a"
