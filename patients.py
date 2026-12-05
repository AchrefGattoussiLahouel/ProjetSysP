
import ast
import pandas as pd
import os
from dotenv import load_dotenv
load_dotenv() 

DATASET_PATH = os.getenv("DATAFILE_PATH_CSV", "data/ptb-xl-a-large-publicly-available-electrocardiography-dataset-1.0.3/ptbxl_database.csv")   
OUTPUT_PATH = os.getenv("OUTPUT_PATH", "selected_patients.csv")
RANDOM_STATE = 42

df = pd.read_csv(DATASET_PATH)
df["scp_codes"] = df["scp_codes"].apply(ast.literal_eval)

# Keep records with the information required by our simulation.
df = df.dropna(subset=["patient_id", "filename_lr"])

# Select candidate recordings for each category.
normal = df[
    df["scp_codes"].apply(lambda c: "SR" in c and "NORM" in c)
]

afib = df[
    df["scp_codes"].apply(lambda c: "AFIB" in c)
]

noisy = df[
    df["static_noise"].notna() | df["burst_noise"].notna()
]

# Select one recording per patient within each category.
normal = normal.drop_duplicates(subset="patient_id")
afib = afib.drop_duplicates(subset="patient_id")
noisy = noisy.drop_duplicates(subset="patient_id")

# Randomly select the requested number of patients.
chosen_groups = []
used_patients = set()

for group, number in [(normal, 5), (afib, 3), (noisy, 2)]:
    candidates = group[
        ~group["patient_id"].isin(used_patients)
    ]

    selected = candidates.sample(
        n=min(number, len(candidates)),
        random_state=RANDOM_STATE
    )

    chosen_groups.append(selected)
    used_patients.update(selected["patient_id"])

chosen = pd.concat(chosen_groups)

# Clean age for display because PTB-XL stores ages over 89 as ~300.
chosen["age"] = chosen["age"].clip(upper=90)

# Assign one simulated device to each selected patient.
chosen = chosen.reset_index(drop=True)
chosen["device_id"] = [
    f"DEVICE_{i+1:02d}" for i in range(len(chosen))
]

columns = [
    "device_id",
    "ecg_id",
    "patient_id",
    "age",
    "sex",
    "scp_codes",
    "filename_lr"
]

chosen[columns].to_csv(OUTPUT_PATH, index=False)

print(chosen[columns].to_string(index=False))
print("Saved:", len(chosen), "patients")
