import json, os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools')
M = 'local.meridian/access'
S = lambda **p: p
def obj(props, req=None):
    return {"type": "object", "additionalProperties": False, "required": req if req is not None else list(props), "properties": props}
str_ = lambda n, **k: {"type": "string", "maxLength": n, **k}
TAG = {"$ref": "../../tokens/scan-assertion.schema.json#/$defs/Claims/properties/tag"}
SUFFIX = {"$ref": "../../shared/conversation.schema.yaml#/$defs/TagSuffix"}
FLIGHT = {"$ref": "../../shared/conversation.schema.yaml#/$defs/FlightNumber"}
APT = {"$ref": "../../shared/conversation.schema.yaml#/$defs/AirportCode"}
FSTATUS = {"$ref": "../../shared/conversation.schema.yaml#/$defs/FlightStatus"}
EXC = {"$ref": "../../shared/conversation.schema.yaml#/$defs/BagException"}
REF = {"$ref": "../../shared/conversation.schema.yaml#/$defs/ReportReference"}
DATE = {"type": "string", "format": "date"}
TS = {"type": "string", "format": "date-time"}
BELT = {"$ref": "../../shared/conversation.schema.yaml#/$defs/BeltNumber"}
RO = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}
def W(destructive, idem): return {"readOnlyHint": False, "destructiveHint": destructive, "idempotentHint": idem, "openWorldHint": False}
def acc(scope, cls, injected=None):
    a = {"scope": scope, "class": cls}
    if injected: a["injected"] = injected; a["llm_selector"] = "bag"
    return {M: a}
INJ = ["tag"]
def tool(name, title, desc, inp, out, ann, meta):
    return {"name": name, "title": title, "description": desc, "inputSchema": inp, "outputSchema": out, "annotations": ann, "_meta": meta}

servers = {
 "airport-ops": ("https://airport-ops.meridian.local", [
  tool("find_flight", "Find a flight", "Find an arriving flight and its baggage belt. Give flight_no, or airline and origin. Matching ignores case: origin is a city name or IATA airport code, airline a name or IATA code. With date: that day only. Without date: arrivals from 24 h ago to 12 h ahead (airport time), newest first; the same flight number can appear twice. No match: flights is empty.",
       {"type": "object", "additionalProperties": False, "properties": {"flight_no": FLIGHT, "airline": str_(60), "origin": str_(60), "date": DATE},
        "anyOf": [{"required": ["flight_no"]}, {"required": ["airline", "origin"]}]},
       obj({"flights": {"type": "array", "maxItems": 5, "items": obj({"flight": FLIGHT, "airline": str_(60), "origin": str_(60), "scheduled_at": TS, "estimated_at": TS,
            "status": FSTATUS, "belt": BELT, "previous_belt": BELT, "first_bag_at": TS}, ["flight", "airline", "origin", "scheduled_at", "status"])}}),
       RO, acc("flights:read", "public")),
  tool("get_belt_status", "Belt status", "Which flights are on a belt and whether bags are being delivered.",
       obj({"belt": BELT}),
       obj({"belt": BELT, "state": {"enum": ["idle", "delivering", "finished"]}, "flights": {"type": "array", "maxItems": 6, "items": FLIGHT}, "last_bag_at": TS}, ["belt", "state", "flights"]),
       RO, acc("belts:read", "public")),
  tool("get_airport_info", "Airport information", "Location and opening hours of a baggage-related place in the airport.",
       obj({"topic": {"enum": ["baggage_office", "lost_property", "oversized_baggage", "customs", "transport", "airline_desk"]}}),
       obj({"topic": str_(40), "place": str_(60), "description": str_(300), "opening_hours": str_(60), "phone": str_(20, description="The office's public number."), "map_ref": {"type": "string", "pattern": "^map-[a-z0-9-]{1,36}$"}}, ["topic", "place", "description"]),
       RO, acc("airport-info:read", "public")),
  tool("announce_on_belt", "Announce on a belt", "Queue an announcement on a belt's display. Staff only.",
       obj({"belt": BELT, "message": str_(200, minLength=1)}),
       obj({"announcement_id": str_(40), "queued": {"const": True}}),
       W(False, False), acc("belts:announce", "staff")),
 ]),
 "airline-dcs": ("https://airline-dcs.meridian.local", [
  tool("get_checked_bags", "Checked bags on the booking", "Bags checked on the passenger's booking and where they were checked to. Needs a verified scan. Unknown tag: tool error not_found.",
       obj({"tag": TAG}),
       obj({"tag_suffix": SUFFIX, "bags_on_booking": {"type": "integer", "minimum": 0, "maximum": 20},
            "legs": {"type": "array", "maxItems": 6, "items": obj({"flight": FLIGHT, "from": APT, "to": APT, "date": DATE})},
            "checked_to": APT, "through_checked": {"type": "boolean"}, "accepted_at": TS}),
       RO, acc("booking-bags:read", "passenger", INJ)),
  tool("get_passenger_details", "Passenger details", "Name, contact and seat for a booking. Staff only.",
       obj({"booking_ref": {"type": "string", "pattern": "^[A-Z0-9]{6}$"}}),
       obj({"name": str_(100), "email": str_(100), "phone": str_(20), "seat": str_(4)}, ["name"]),
       RO, acc("passengers:read", "staff")),
 ]),
 "bag-tracking": ("https://bag-tracking.meridian.local", [
  tool("get_bag_journey", "Bag journey", "Tracking events for the passenger's bag, the latest one, and any exception. Needs a verified scan. Unknown tag: tool error not_found.",
       obj({"tag": TAG}),
       obj({"tag_suffix": SUFFIX,
            "events": {"type": "array", "maxItems": 20, "items": obj({"at": TS, "station": APT, "event": {"enum": ["accepted", "loaded", "transferred", "arrived", "on_belt", "exception"]}, "flight": FLIGHT, "container": str_(12)}, ["at", "station", "event"])},
            "exception": EXC},
           ["tag_suffix", "events"]),
       RO, acc("bag-events:read", "passenger", INJ)),
  tool("list_bags_on_flight", "Bags on a flight", "Every tag on a flight. Staff only.",
       obj({"flight_no": FLIGHT, "date": DATE}),
       obj({"tags": {"type": "array", "maxItems": 1000, "items": TAG}}),
       RO, acc("flight-bags:read", "staff")),
 ]),
 "mishandled-bags": ("https://mishandled-bags.meridian.local", [
  tool("get_delayed_bag_report", "Delayed bag report", "Status of the delayed-bag report for the passenger's bag. Needs a verified scan. Known tag, no report: found false. Unknown tag: tool error not_found.",
       obj({"tag": TAG}),
       obj({"found": {"type": "boolean"},
            "tag_suffix": SUFFIX,
            "report": obj({"reference": REF,
                           "status": {"enum": ["open", "bag_located", "out_for_delivery", "delivered", "closed"]}, "created_at": TS,
                           "reflight": obj({"flight": FLIGHT, "date": DATE}), "delivery_eta": TS, "next_step": str_(200)}, ["reference", "status", "created_at", "next_step"])},
           ["found", "tag_suffix"]),
       RO, acc("bag-reports:read", "passenger", INJ)),
  tool("create_delayed_bag_report", "Create delayed bag report", "Open a delayed-bag report. Staff only in this version.",
       obj({"tag": TAG, "contact_phone": str_(20), "contact_email": str_(100), "delivery_address": str_(300)}, ["tag", "delivery_address"]),
       obj({"reference": REF}),
       W(False, False), acc("bag-reports:create", "staff")),
  tool("close_report", "Close a report", "Close a delayed-bag report. Staff only.",
       obj({"report_ref": REF}),
       obj({"closed": {"const": True}}),
       W(True, True), acc("bag-reports:manage", "staff")),
 ]),
}
for name, (rs, tools) in servers.items():
    doc = {"$comment": "MCP tools/list for this system. Access rules in _meta['local.meridian/access'] (meaning: contracts/README.md, 'MCP tools'); scopes must match contracts/identity/scopes.yaml. Errors: ../tool-error.schema.json.",
           "server": name, "endpoint": f"/{name}/mcp", "resource_server": rs, "tools": tools}
    with open(os.path.join(OUT, f"{name}.tools.json"), "w") as f:
        json.dump(doc, f, indent=2, ensure_ascii=False); f.write("\n")
print("written", list(servers))
