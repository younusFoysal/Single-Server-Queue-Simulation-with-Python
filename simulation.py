import pandas as pd
import random

# ---------- CONFIG ----------
num_customers = 6  # change this to simulate more customers

# ---------- Mapping functions ----------
def map_random_to_iat(r):
    r = r % 1000
    if 0 <= r <= 125: return 1
    elif 126 <= r <= 250: return 2
    elif 251 <= r <= 375: return 3
    elif 376 <= r <= 500: return 4
    elif 501 <= r <= 625: return 5
    elif 626 <= r <= 750: return 6
    elif 751 <= r <= 875: return 7
    else: return 8

def map_random_to_service(r):
    r = r % 100
    if 0 <= r <= 10: return 1
    elif 11 <= r <= 30: return 2
    elif 31 <= r <= 60: return 3
    elif 61 <= r <= 85: return 4
    elif 86 <= r <= 95: return 5
    else: return 6

# ---------- Generate random digits ----------
rand_iat = [random.randint(0, 999) for _ in range(num_customers-1)]  # 1st has none
rand_service = [random.randint(0, 99) for _ in range(num_customers)]

# ---------- Build initial DataFrame ----------
df = pd.DataFrame({
    "Customer": range(1, num_customers + 1),
    "Ran IAT": [None] + rand_iat,
    "Ran Ser. T": rand_service
})

# ---------- Map random digits ----------
df["IAT"] = df["Ran IAT"].apply(lambda x: map_random_to_iat(int(x)) if pd.notna(x) else 0)
df["Service ti"] = df["Ran Ser. T"].apply(lambda x: map_random_to_service(int(x)))

# ---------- Initialize columns ----------
df["Arrival Ti"] = 0
df["TSB"] = 0
df["wait t"] = 0
df["TSE"] = 0
df["Time spent"] = 0
df["Idel"] = 0

# ---------- Simulation core ----------
for i in range(len(df)):
    if i == 0:
        df.loc[i, "Arrival Ti"] = 0
        df.loc[i, "TSB"] = 0
    else:
        df.loc[i, "Arrival Ti"] = df.loc[i-1, "Arrival Ti"] + df.loc[i, "IAT"]
        df.loc[i, "TSB"] = max(df.loc[i, "Arrival Ti"], df.loc[i-1, "TSE"])
    df.loc[i, "wait t"] = df.loc[i, "TSB"] - df.loc[i, "Arrival Ti"]
    df.loc[i, "TSE"] = df.loc[i, "TSB"] + df.loc[i, "Service ti"]
    df.loc[i, "Time spent"] = df.loc[i, "TSE"] - df.loc[i, "Arrival Ti"]
    df.loc[i, "Idel"] = 0 if i == 0 else max(0, df.loc[i, "Arrival Ti"] - df.loc[i-1, "TSE"])

# ---------- Summary metrics ----------
avg_wait = df["wait t"].mean()
prob_wait = (df["wait t"] > 0).mean()
idle_frac = df["Idel"].sum() / df["TSE"].iloc[-1]
avg_service = df["Service ti"].mean()
avg_iat = df["IAT"][1:].mean() if len(df) > 1 else 0
avg_wait_waiters = df.loc[df["wait t"] > 0, "wait t"].mean()
avg_time_sys = df["Time spent"].mean()

# ---------- Save to CSV ----------
output_file = "Simulation_output.csv"
df.to_csv(output_file, index=False)

# ---------- Print results ----------
print("\n--- Simulation Table ---")
print(df.to_string(index=False))
print("\n--- Simulation Results ---")
print(f"Average waiting time: {avg_wait:.2f} min")
print(f"Probability customer waits: {prob_wait*100:.2f}%")
print(f"Server idle fraction: {idle_frac*100:.2f}%")
print(f"Average service time: {avg_service:.2f} min")
print(f"Average interarrival time: {avg_iat:.2f} min")
print(f"Average waiting time (who wait): {avg_wait_waiters:.2f} min")
print(f"Average time in system: {avg_time_sys:.2f} min")
print(f"\n✅ Saved as {output_file}")
