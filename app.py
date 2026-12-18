import csv  # Provides tools for reading uploaded CSV files and writing the report.
import io  # Lets Python treat text in memory like a file.
import importlib  # Loads Streamlit dynamically so a helpful message can be shown if it is missing.
import sys  # Provides sys.exit() for displaying that installation message and stopping the app.

try:
    st = importlib.import_module("streamlit")  # Load Streamlit and use "st" as its short name.
except ModuleNotFoundError as exc:
    # Handle a missing Streamlit package here; let unrelated missing modules raise normally.
    if exc.name != "streamlit":
        raise  # Preserve the original error if a dependency other than Streamlit is missing.
    # Stop with a clear instruction instead of showing an unexplained import error.
    sys.exit("Streamlit is required. Install it with: python -m pip install streamlit")


def load_devices(file):  # Convert an uploaded CSV file into a normalized set of device names.
    text = file.getvalue().decode("utf-8-sig")  # Read the uploaded bytes as UTF-8, allowing a byte-order mark.
    # Parse CSV rows by column name, then trim spaces and uppercase each device for reliable matching.
    return {row["device"].strip().upper() for row in csv.DictReader(io.StringIO(text))}

st.title("BlindSpot")  # Display the app's title.
st.write("Find unmanaged and unprotected devices.")  # Explain the app's purpose to the user.

network_file = st.file_uploader("Network list", type="csv")  # Let the user upload the list of devices seen on the network.
intune_file = st.file_uploader("Managed list (Intune)", type="csv")  # Let the user upload devices managed by Intune.
defender_file = st.file_uploader("Protected list (Defender)", type="csv")  # Let the user upload devices protected by Defender.

# Compare devices only after all three CSV files have been uploaded.
if network_file and intune_file and defender_file:
    network = load_devices(network_file)  # Read and normalize the network device names.
    intune = load_devices(intune_file)  # Read and normalize the Intune-managed device names.
    defender = load_devices(defender_file)  # Read and normalize the Defender-protected device names.

    results = []  # Collect one risk assessment and recommended action per network device.
    for device in sorted(network):  # Process network devices alphabetically for consistent output.
        if device not in defender:  # A device absent from Defender is considered high risk.
            risk, action = "HIGH", "Onboard to Defender"  # Recommend Defender onboarding.
            if device not in intune:
                action = "Enrol in Intune and onboard to Defender"  # Recommend both steps if it is also unmanaged.
        elif device not in intune:  # If protected but not Intune-managed, classify it as medium risk.
            risk, action = "MEDIUM", "Enrol in Intune"  # Recommend enrolling it in Intune.
        else:
            risk, action = "OK", "No action needed"  # A device present in both lists needs no action.
        results.append({"Device": device, "Risk": risk, "Action": action})  # Save this device's assessment.

    high = sum(r["Risk"] == "HIGH" for r in results)  # Count high-risk devices for the summary.
    medium = sum(r["Risk"] == "MEDIUM" for r in results)  # Count medium-risk devices for the summary.

    col1, col2, col3 = st.columns(3)  # Create three side-by-side spaces for summary metrics.
    col1.metric("Total devices", len(results))  # Show how many network devices were assessed.
    col2.metric("High risk", high)  # Show the number of high-risk devices.
    col3.metric("Medium risk", medium)  # Show the number of medium-risk devices.

    order = {"HIGH": 0, "MEDIUM": 1, "OK": 2}  # Assign sort priorities so higher risks appear first.
    results.sort(key=lambda r: order[r["Risk"]])  # Sort the assessments by risk priority.

    icons = {"HIGH": "🔴 HIGH", "MEDIUM": "🟠 MEDIUM", "OK": "🟢 OK"}  # Add a visual indicator for each risk level.
    # Display the results and replace the plain risk labels with their visual versions.
    st.table([{**r, "Risk": icons[r["Risk"]]} for r in results])

    report = io.StringIO()  # Create an in-memory text file to hold the downloadable CSV report.
    writer = csv.DictWriter(report, fieldnames=["Device", "Risk", "Action"])  # Set the report's columns and their order.
    writer.writeheader()  # Write the column names as the first row of the CSV.
    writer.writerows(results)  # Write one CSV row for each assessed device.

    # Provide the generated report as a CSV download in the app.
    st.download_button("Download report", report.getvalue(),
                       "blindspot_report.csv", "text/csv")