
from analytics.metrics import load_trials
from scipy.stats import ttest_ind
from statsmodels.stats.proportion import proportions_ztest


df = load_trials()

# Exclude the two earlier manual test trials
df = df[df["trial_id"] > 2]

button = df[df["control_method"] == "button"]
p300 = df[df["control_method"] == "mock_p300"]


# TEST 1: Compare success rates

success_counts = [
    button["success"].sum(),
    p300["success"].sum()
]

sample_sizes = [
    len(button),
    len(p300)
]

z_stat, p_value = proportions_ztest(
    success_counts,
    sample_sizes
)

print("\n--- SUCCESS RATE COMPARISON ---")

print("Button success rate:", button["success"].mean())
print("P300 success rate:", p300["success"].mean())
print("Z-statistic:", z_stat)
print("P-value:", p_value)


# TEST 2: Compare successful retrieval durations

button_duration = button[
    button["success"] == 1
]["duration_seconds"]

p300_duration = p300[
    p300["success"] == 1
]["duration_seconds"]

t_stat, p_value = ttest_ind(
    button_duration,
    p300_duration,
    equal_var=False
)

print("\n--- EXECUTION DURATION COMPARISON ---")

print("Button mean:", button_duration.mean())
print("P300 mean:", p300_duration.mean())
print("T-statistic:", t_stat)
print("P-value:", p_value)

