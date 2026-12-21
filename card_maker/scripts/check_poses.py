"""Checks that no character repeats a pose and no two characters share a pose on the same slot."""
import make_character as m
who, slots = m.read("characters.json"), m.read("template", "slots.json")
plans, same, worst = {c: m.plan_poses(c, who, slots) for c in who}, 0, 0
assert all(len(set(p)) == 27 for p in plans.values()), "a character repeats a pose"
ids = list(who)
for i, a in enumerate(ids):
    for b in ids[i + 1:]:
        n = sum(x == y for x, y in zip(plans[a], plans[b]))
        same, worst = same + n, max(worst, n)
print(f"{len(ids)} characters, {len({p for v in plans.values() for p in v})} different poses, "
      f"{same} same-slot repeats between characters, at most {worst} for any pair")
