import wfdb
import pandas as pd
import os
from dotenv import load_dotenv
load_dotenv()

RECORDS_PATH = os.getenv("DATAFILE_PATH_RECORDS", "data/ptb-xl-a-large-publicly-available-electrocardiography-dataset-1.0.3/")

def load_lead_ii(filename_lr):

    record_path = os.path.join(RECORDS_PATH, filename_lr)

    record = wfdb.rdrecord(record_path)

    if "II" not in record.sig_name:
        raise ValueError("Lead II is not available in this recording.")

    lead_index = record.sig_name.index("II")

    signal = record.p_signal[:, lead_index]

    return signal, record.fs



def load_selected_patients(file_path="selected_patients.csv"):
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"The file '{file_path}' does not exist.")

    chosen = pd.read_csv(file_path)
    patients = []
    for _, row in chosen.iterrows():
        signal, fs = load_lead_ii(row["filename_lr"])
        patients.append((row["device_id"], signal, fs,int(row["patient_id"]), int(row["ecg_id"])))
    return patients
