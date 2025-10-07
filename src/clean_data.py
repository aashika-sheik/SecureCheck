import pandas as pd
import os

# Input CSV in data/raw
input_path = "C:\\Users\\Admin\\OneDrive\\Desktop\\SecureCheck\\data\\raw\\traffic_stops - traffic_stops_with_vehicle_number.csv"

# Output folder in data/clean
output_folder = "C:\\Users\\Admin\\OneDrive\\Desktop\\SecureCheck\\data\\clean"
os.makedirs(output_folder, exist_ok=True)
output_path = os.path.join(output_folder, "traffic_stops_cleaned.csv")

# Load dataset
data = pd.read_csv(input_path)
print("Original data preview:")
print(data.head())

# No cleaning needed since there are no missing values
cleaned_data = data

# Save CSV
cleaned_data.to_csv(output_path, index=False)
print(f"CSV saved to: {output_path}")

