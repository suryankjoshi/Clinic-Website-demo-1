# pages/2_Symptoms.py — parent → [subtypes], one note per parent
import streamlit as st
from services.date_utils import get_today
from services.db_adapter import get_patient, ensure_visit, save_visit
from services.firebase_init import init_firebase

st.set_page_config(page_title="Symptoms", page_icon="📝", layout="wide")

# ---------- Firestore helpers ----------
_db, _ = init_firebase()

def fetch_common_symptoms_full() -> list[dict]:
    docs = _db.collection("common_symptoms").stream()
    out = []
    for d in docs:
        data = d.to_dict() or {}
        key = (data.get("key") or d.id).strip()
        label = data.get("label") or key.replace("_", " ").title()
        out.append({"key": key, "label": label})
    return out

def group_parents(items: list[dict]) -> dict:
    """
    Group by first token before '_' as parent.
    Standalone items become parents with no subtypes.
    Returns:
      { parent_key: {
          "parent_label": "...",
          "subtypes": [{"key": full_key, "child": child_key, "label": label}, ...]  # child= part after 'parent_'
        }}
    """
    buckets = {}
    for it in items:
        k = it["key"]
        first, *rest = k.split("_", 1)
        parent = first if rest else k
        buckets.setdefault(parent, []).append(it)

    grouped = {}
    for parent, arr in buckets.items():
        subs = []
        for it in arr:
            full = it["key"]
            if full == parent:  # ignore explicit parent doc if it exists
                continue
            child = full[len(parent)+1:] if full.startswith(parent + "_") else full
            child_label = child.replace("_", " ").title()
            subs.append({"key": it["key"], "child": child, "label": child_label})
        subs.sort(key=lambda x: x["label"].lower())
        grouped[parent] = {
            "parent_label": parent.replace("_", " ").title(),
            "subtypes": subs  # could be empty (standalone parent)
        }
    return grouped

def get_pid() -> str | None:
    qp = st.query_params
    if "pid" in qp and qp["pid"]:
        return qp["pid"]
    return st.session_state.get("pid")

def goto_examination(pid: str):
    st.session_state["pid"] = pid
    st.query_params["pid"] = pid
    st.switch_page("pages/3_Examination Findings.py")

def today_ddmmyyyy() -> str:
    return get_today().strftime("%d%m%Y")

# ---------- page ----------
pid = get_pid()
if not pid:
    st.error("No patient selected. Open this page from Home.")
    st.stop()

patient = get_patient(pid)
if patient is None:
    st.error("Patient not found.")
    st.stop()

left, right = st.columns([3, 2])
with left: st.title("Symptoms")
with right:
    st.metric("Patient", patient.get("name", ""))
    a = patient.get("age", {}) or {}
    st.caption(f"Age: {a.get('years',0)}y {a.get('months',0)}m {a.get('days',0)}d")

st.divider()

visit_id = today_ddmmyyyy()
visit = ensure_visit(pid, visit_id, defaults={"date": get_today().isoformat()})

# Prefill: new schema
pref_parent_to_children: dict = visit.get("symptoms") or {}          # { parent: [child1, child2] }
pref_parent_notes: dict = visit.get("symptoms_notes") or {}          # { parent: "note" }

# Load and group master list
items = fetch_common_symptoms_full()
groups = group_parents(items)

st.markdown("### Select symptoms (parent shows subtypes). One note per parent.")
parent_to_children: dict[str, list[str]] = {}
parent_notes: dict[str, str] = {}

for parent, info in sorted(groups.items(), key=lambda kv: kv[1]["parent_label"].lower()):
    parent_label = info["parent_label"]
    subtypes = info["subtypes"]  # list of {"key": full, "child": child, "label": label}

    # Was this parent previously selected?
    pre_children = set(pref_parent_to_children.get(parent, []))

    # Parent checkbox: on if any child was saved OR (for standalone) if parent itself saved with empty list
    parent_checked_default = len(pre_children) > 0 or (parent in pref_parent_to_children and len(pref_parent_to_children[parent]) == 0)
    parent_on = st.checkbox(parent_label, key=f"cb_parent_{parent}", value=parent_checked_default)

    if not parent_on:
        continue

    chosen_children: list[str] = []

    if subtypes:
        st.caption(f"Subtypes for {parent_label}")
        cols = st.columns(2) if len(subtypes) > 1 else [st.container()]
        for i, s in enumerate(subtypes):
            with cols[i % len(cols)]:
                # Default checked only if previously saved
                default_sel = (s["child"] in pre_children)
                child_label = s["child"].replace("_", " ").title()
                sel = st.checkbox(child_label, key=f"cb_child_{s['key']}", value=default_sel)
                if sel:
                    chosen_children.append(s["child"])
    else:
        # Standalone parent: selecting parent means an empty list of children
        chosen_children = []

    # One note per parent; prefill from saved notes
    note_val = st.text_area(
        f"Note — {parent_label}",
        value=pref_parent_notes.get(parent, ""),
        key=f"note_parent_{parent}",
        height=80,
    )

    parent_to_children[parent] = chosen_children
    parent_notes[parent] = note_val

# Important / Extra (unchanged)
st.markdown("### Important past information")
important_past_info = st.text_area(
    " ",
    value=visit.get("symptoms_important", "") or "",
    key="important_past_info",
    height=120,
    label_visibility="collapsed",
)

st.markdown("### Extra notes")
extra_notes = st.text_area(
    "  ",
    value=visit.get("symptoms_extra", "") or "",
    key="extra_notes",
    height=140,
    label_visibility="collapsed",
)

c1, c2 = st.columns([2, 2])
with c1:
    save_btn = st.button("Save", type="primary")
with c2:
    next_btn = st.button("Save & Next → Examination")

def do_save():
    patch = {
        "date": get_today().isoformat(),
        # Clean format:
        #   symptoms:       { parent: ["child1","child2"] }
        #   symptoms_notes: { parent: "note" }
        "symptoms": parent_to_children,
        "symptoms_notes": parent_notes,
        "symptoms_important": (important_past_info or "").strip(),
        "symptoms_extra": (extra_notes or "").strip(),
    }
    save_visit(pid, visit_id, patch)

if save_btn:
    do_save()
    st.success("Symptoms saved.")

if next_btn:
    do_save()
    goto_examination(pid)
