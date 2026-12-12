"""Restore the skill component of Rahl's Might's fixed Deception (#1321)."""

NAME = "Rahl's Might"
PATH = "/page/Item:Rahl%27s_Might"
VIA = "Rahl’s Might’s Deception"


def restore(records, receipt):
    hosts = [item for item in records if item["name"] == NAME]
    if len(hosts) != 1 or not receipt:
        raise ValueError("Review Rahl's Might host or receipt")
    host = hosts[0]
    identity = (NAME, PATH, 18, "Weapon", "Quarterstaffs")
    keys = ("name", "url", "ml", "slot", "type")
    if (tuple(host.get(k) for k in keys) != identity
            or tuple(receipt.get(k) for k in keys) != identity
            or receipt.get("revision") != 678008
            or receipt["prefix"][2:5] != ["Improved Destruction", "Deception", "One of the following"]
            or receipt["tooltips"].get("Deception") != "+3 Enhancement Bluff and a small chance of brief darkness on the target."):
        raise ValueError("Review Rahl's Might identity, position or Deception tooltip")
    grants = host["affixes"]
    if ([a["name"] for a in grants[2:4]] != ["Improved Destruction", "Deception"]
            or grants[3].get("type") != "Bool" or str(grants[3].get("value")) != "1"
            or any(a["name"] == "Bluff" for a in grants)):
        raise ValueError("Review Rahl's Might fixed Deception presence")
    host["affixes"] = [*grants[:4], dict(name="Bluff", type="Enhancement", value="3", via=VIA), *grants[4:]]
