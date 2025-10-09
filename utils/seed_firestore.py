# seed_firestore.py
import sys, json, os
import firebase_admin
from firebase_admin import credentials, firestore

# ---- EDIT THIS PATH ONCE ----
KEY_PATH = r"C:\Users\surya\Desktop\Clinic_Website_1\firebase_key.json"

def load_items(json_path):
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Accept: list[str], list[dict], or dict with a list value
    if isinstance(data, list):
        items = data
    elif isinstance(data, dict):
        first_list = next((v for v in data.values() if isinstance(v, list)), None)
        if first_list is None:
            raise ValueError("JSON dict does not contain a list to import.")
        items = first_list
    else:
        raise ValueError("JSON must be a list or a dict containing a list.")

    out = []
    for it in items:
        if isinstance(it, str):
            key = it.strip().lower().replace(" ", "_")
            out.append({"id": key, "doc": {"key": key, "label": it.strip()}})
        elif isinstance(it, dict):
            key = (it.get("key") or it.get("id") or it.get("label") or "").strip()
            if not key:
                raise ValueError(f"Item missing key/id/label: {it}")
            doc_id = key.lower().replace(" ", "_")
            doc = {"key": doc_id}
            if "label" in it and it["label"]:
                doc["label"] = it["label"]
            out.append({"id": doc_id, "doc": doc})
        else:
            raise ValueError(f"Unsupported item type: {type(it)}")
    return out

def main():
    if len(sys.argv) != 3:
        print("Usage: python seed_firestore.py <collection_name> <json_path>")
        sys.exit(1)

    collection = sys.argv[1]
    json_path = sys.argv[2]
    if not os.path.exists(json_path):
        print(f"JSON not found: {json_path}")
        sys.exit(1)

    if not firebase_admin._apps:
        cred = credentials.Certificate(KEY_PATH)
        firebase_admin.initialize_app(cred)

    db = firestore.client()

    batch = db.batch()
    items = load_items(json_path)
    for i, item in enumerate(items, 1):
        ref = db.collection(collection).document(item["id"])
        batch.set(ref, item["doc"], merge=True)
        # Commit every 400 to stay under batch limit (500)
        if i % 400 == 0:
            batch.commit()
            batch = db.batch()
    batch.commit()

    print(f"Imported {len(items)} documents into '{collection}'.")

if __name__ == "__main__":
    main()
