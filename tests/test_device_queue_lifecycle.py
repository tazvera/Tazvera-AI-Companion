import pytest
from device_bridge import DeviceBridgeError, DeviceQueue

def test_enqueue_records_command_and_timestamp():
    q=DeviceQueue(); c=q.enqueue("cmd-1","lights.set",{"enabled":True})
    assert c.command_id=="cmd-1" and c.name=="lights.set" and c.queued_at and q.pending()==[c]

@pytest.mark.parametrize("command_id,name",[("","lights.set"),(None,"lights.set"),("cmd",""),("cmd",None)])
def test_missing_command_identity_rejected(command_id,name):
    with pytest.raises(DeviceBridgeError): DeviceQueue().enqueue(command_id,name,{})

@pytest.mark.parametrize("payload",["text",42,[],True])
def test_non_object_payload_rejected(payload):
    with pytest.raises(DeviceBridgeError): DeviceQueue().enqueue("cmd","lights.set",payload)

def test_enqueue_copies_payload_mapping():
    payload={"value":1}; c=DeviceQueue().enqueue("cmd","set",payload)
    payload["outside"]=2
    assert "outside" not in c.payload

def test_duplicate_ids_rejected_even_after_delivery():
    q=DeviceQueue(); q.enqueue("cmd","set",{}); q.deliver("cmd")
    with pytest.raises(DeviceBridgeError,match="already exists"): q.enqueue("cmd","reset",{})

def test_delivery_removes_command_from_pending_once():
    q=DeviceQueue(); original=q.enqueue("cmd","set",{})
    assert q.deliver("cmd")==original and q.pending()==[]
    with pytest.raises(DeviceBridgeError): q.deliver("cmd")

def test_unknown_command_cannot_be_delivered():
    with pytest.raises(DeviceBridgeError,match="No such command"): DeviceQueue().deliver("missing")

def test_clear_removes_pending_and_delivered_commands():
    q=DeviceQueue(); q.enqueue("one","one",{}); q.enqueue("two","two",{})
    q.deliver("one"); assert q.clear()==1 and q.pending()==[]
    q.enqueue("one","reused",{}); assert len(q.pending())==1

def test_pending_returns_snapshot_not_internal_list():
    q=DeviceQueue(); q.enqueue("one","one",{})
    snapshot=q.pending(); snapshot.clear()
    assert len(q.pending())==1

def test_empty_clear_is_idempotent():
    q=DeviceQueue(); assert q.pending()==[] and q.clear()==0 and q.clear()==0
