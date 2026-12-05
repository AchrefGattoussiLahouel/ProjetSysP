import pandas as pd
import wfdb

chosen = pd.read_csv("selected_patients.csv")

files = []
for path in chosen["filename_lr"]:      
    files.append(path + ".dat")         
    files.append(path + ".hea")         
    
wfdb.dl_files("ptb-xl/1.0.3", "data/ptbxl", files)
print("downloaded", len(files), "files")