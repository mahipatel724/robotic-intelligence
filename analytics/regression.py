
import statsmodels.formula.api as smf
from analytics.metrics import load_trials


df = load_trials()

# Exclude manual test trials
df = df[df["trial_id"] > 2].copy()

# LINEAR REGRESSION
# Analyze duration among successful trials

successful = df[df["success"] == 1]

linear_model = smf.ols(
    "duration_seconds ~ C(control_method) + C(object_id)",
    data=successful
).fit()

print("\n--- LINEAR REGRESSION ---")
print(linear_model.summary())


# LOGISTIC REGRESSION
# Analyze probability of retrieval success

logistic_model = smf.logit(
    "success ~ C(control_method) + C(object_id)",
    data=df
).fit(disp=False)

print("\n--- LOGISTIC REGRESSION ---")
print(logistic_model.summary())
