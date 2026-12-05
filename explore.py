import os
import pandas as pd
from ast import literal_eval

DATASET_PATH = os.get_environ("DATAFILE_PATH_CSV", "data/ptb-xl-a-large-publicly-available-electrocardiography-dataset-1.0.3/ptbxl_database.csv")   
df = pd.read_csv(
    DATASET_PATH,
    index_col="ecg_id"
)

# 2. Explore dataset structure
print("Dataset shape:", df.shape)
print("Columns:", df.columns.tolist())

# 3. Convert scp_codes from strings into dictionaries
df["scp_codes"] = df["scp_codes"].apply(literal_eval)

# 4. Explore patients and recordings
print("\nNumber of ECG recordings:", len(df))
print("Number of distinct patients:", df["patient_id"].nunique())

recordings_per_patient = df.groupby("patient_id").size()

print(
    "Patients with multiple recordings:",
    (recordings_per_patient > 1).sum()
)

print(
    "Maximum recordings for one patient:",
    recordings_per_patient.max()
)

# 5. Select recordings using annotations
afib = df[df["scp_codes"].apply(lambda c: "AFIB" in c)]

normal = df[
    df["scp_codes"].apply(
        lambda c: "SR" in c and "NORM" in c
    )
]

noisy = df[df["static_noise"].notna()]

print("\nAFIB recordings:", len(afib))
print("Normal sinus rhythm recordings:", len(normal))
print("Recordings with static noise:", len(noisy))

# 6. Inspect one ECG recording
print("\nExample recording:")
print(
    df.loc[1, [
        "patient_id",
        "age",
        "sex",
        "scp_codes",
        "filename_lr"
    ]]
)

# 7. Inspect actual noise annotations
print("\nExamples of static noise annotations:")
print(df["static_noise"].dropna().head())