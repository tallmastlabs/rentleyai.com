#!/usr/bin/env python3
"""Checks for snapshot.py with made-up boards. No network."""
import importlib.util, os, sys
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("snapshot", os.path.join(os.path.dirname(os.path.abspath(__file__)), "snapshot.py"))
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)

green = {"jobs": [
    {"id": 1, "title": "Elf  &amp; Safety", "company_name": "Acme", "location": {"name": "Oslo"}, "first_published": "2026-12-25T00:10:00-05:00", "absolute_url": "https://x.example/1"},
    {"id": 2, "title": "Old", "company_name": "Acme", "location": None, "first_published": "2026-12-10T00:10:00-05:00", "absolute_url": "https://x.example/2"},
    {"id": 3, "title": "No date", "company_name": "Acme", "first_published": None, "absolute_url": "https://x.example/3"}, 7]}
lever = [{"id": "z", "text": "Baker", "categories": {"allLocations": ["Rome", "Bari"]}, "createdAt": 1700000000000, "hostedUrl": "https://jobs.lever.co/some-co/z"}]
def get(u):
    return (0, None) if "gone" in u else (200, green) if "greenhouse" in u else (200, lever)
out = s.snapshot(["greenhouse:acme", "lever:some-co", "greenhouse:gone"], get)
assert out["read"] == ["greenhouse:acme", "lever:some-co"] and out["at"].endswith("Z")
assert out["jobs"] == [
    ["greenhouse:acme", "1", "Acme", "Elf & Safety", "Oslo", "2026-12-25T00:10:00-05:00", "https://x.example/1"],
    ["lever:some-co", "z", "Some Co", "Baker", "Rome | Bari", 1700000000000, "https://jobs.lever.co/some-co/z"]], out["jobs"]
assert s.unpack(s.pack(out)) == out
print("all good")
