import csv

def load_devices(filename):
    devices = set()
    with open(filename, newline="", encoding="utf-8-sig") as file:
        for row in csv.DictReader(file):
            devices.add(row["device"].strip().upper())
    return devices

network  = load_devices("network.csv")
intune   = load_devices("intune.csv")
defender = load_devices("defender.csv")

for device in sorted(network):
    problems = []
    if device not in intune:
        problems.append("not managed")
    if device not in defender:
        problems.append("not protected")

    if not problems:
        risk = "OK"
    elif "not protected" in problems:
        risk = "HIGH"
    else:
        risk = "MEDIUM"

    print(device, "|", risk, "|", ", ".join(problems))
    