import csv
import io
import importlib
import sys

try:
    st = importlib.import_module("streamlit")
except ModuleNotFoundError as exc:
    if exc.name != "streamlit":
        raise
    sys.exit("Streamlit is required. Install it with: python -m pip install streamlit")


def load_devices(file):
    text = file.getvalue().decode("utf-8-sig")
    return {row["device"].strip().upper() 
            for row in csv.DictReader(io.StringIO(text))}

st.title("BlindSpot")
st.write("Find unmanaged and unprotected devices.")
st.write("Try it with the sample files below, or upload your own.")
for name in ["network.csv", "intune.csv", "defender.csv"]:
    with open(name, "rb") as f:
        st.download_button(f"Download sample {name}", f, name, "text/csv")
st.warning("Use sample data only. Do not upload real device lists.")

network_file = st.file_uploader("Network list", type="csv")
intune_file = st.file_uploader("Managed list (Intune)", type="csv")
defender_file = st.file_uploader("Protected list (Defender)", type="csv")

if network_file and intune_file and defender_file:
    network = load_devices(network_file)
    intune = load_devices(intune_file)
    defender = load_devices(defender_file)

    results = []
    for device in sorted(network):
        if device not in defender:
            risk, action = "HIGH", "Onboard to Defender"
            if device not in intune:
                action = "Enrol in Intune and onboard to Defender"
        elif device not in intune:
            risk, action = "MEDIUM", "Enrol in Intune"
        else:
            risk, action = "OK", "No action needed"
        results.append({"Device": device, "Risk": risk, "Action": action})

    high = sum(r["Risk"] == "HIGH" for r in results)
    medium = sum(r["Risk"] == "MEDIUM" for r in results)

    col1, col2, col3 = st.columns(3)
    col1.metric("Total devices", len(results))
    col2.metric("High risk", high)
    col3.metric("Medium risk", medium)

    order = {"HIGH": 0, "MEDIUM": 1, "OK": 2}
    results.sort(key=lambda r: order[r["Risk"]])

    icons = {"HIGH": "🔴 HIGH", "MEDIUM": "🟠 MEDIUM", "OK": "🟢 OK"}
    st.table([{**r, "Risk": icons[r["Risk"]]} for r in results])

    report = io.StringIO()
    writer = csv.DictWriter(report, fieldnames=["Device", "Risk", "Action"])
    writer.writeheader()
    writer.writerows(results)

    st.download_button("Download report", report.getvalue(),
                       "blindspot_report.csv", "text/csv")