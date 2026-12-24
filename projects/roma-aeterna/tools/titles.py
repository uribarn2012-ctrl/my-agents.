"""Load the de jure title tree from the vanilla landed_titles files (cached as JSON)."""
import json, os, glob
import pdx

CACHE = os.path.join(os.path.dirname(__file__), "_titles_cache.json")


def load():
    if os.path.exists(CACHE):
        with open(CACHE, encoding="utf-8") as f:
            return json.load(f)
    tree = {}

    def walk(items, parent):
        for k, v in items:
            if k and isinstance(v, list) and k[:2] in ("h_", "e_", "k_", "d_", "c_", "b_"):
                node = {"parent": parent, "children": [], "capital": pdx.get(v, "capital"),
                        "province": pdx.get(v, "province"), "landless": pdx.get(v, "landless")}
                tree[k] = node
                if parent:
                    tree[parent]["children"].append(k)
                walk(v, k)

    for path in sorted(glob.glob(os.path.join(pdx.GAME, "common", "landed_titles", "*.txt"))):
        items, _ = pdx.parse(pdx.read(path))
        walk(items, None)
    with open(CACHE, "w", encoding="utf-8") as f:
        json.dump(tree, f)
    return tree


def counties(tree, key):
    out = []
    stack = [key]
    while stack:
        t = stack.pop()
        if t.startswith("c_"):
            out.append(t)
        else:
            stack.extend(tree[t]["children"])
    return sorted(out)


def baronies(tree, county):
    return [b for b in tree[county]["children"] if b.startswith("b_")]


def ancestor(tree, key, prefix):
    t = tree[key]["parent"]
    while t and not t.startswith(prefix):
        t = tree[t]["parent"]
    return t


if __name__ == "__main__":
    import sys
    tree = load()
    for root in sys.argv[1:]:
        print(root, "parent:", tree[root]["parent"])
        for k in tree[root]["children"]:
            n = len(counties(tree, k)) if not k.startswith("b_") else 0
            subs = [c for c in tree[k]["children"]]
            print("  ", k, "counties:", n, "| ", " ".join(subs[:12]))
